import asyncio
from dataclasses import asdict
from datetime import datetime, timezone
import json
import uuid
from fastapi import WebSocket

from ..adapters.base import CollectionResult, NormalizedProfile
from ..adapters.registry import resolve_adapter
from ..database import AnalysisJob, AuditLog, DetectionResult, SessionLocal, SystemSetting
from .behavioral_analyzer import analyze_behavior
from .content_analyzer import analyze_content
from .engagement_analyzer import analyze_engagement
from .follower_analyzer import analyze_followers
from .image_analyzer import analyze_image
from .metadata_analyzer import analyze_metadata
from .ml_classifier import ml_classifier
from .network_analyzer import analyze_network


def log_audit(action: str, target: str = "", outcome: str = "SUCCESS", details: str = "", actor: str = "analyst") -> None:
    with SessionLocal() as db:
        db.add(AuditLog(action=action, actor=actor, target=target, outcome=outcome, details=details))
        db.commit()


def _get_setting(key: str, default: str) -> str:
    with SessionLocal() as db:
        row = db.get(SystemSetting, key)
        return row.value if row else default


class AnalysisBroadcaster:
    def __init__(self) -> None:
        self._channels: dict[str, set[WebSocket]] = {}

    async def connect(self, analysis_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self._channels.setdefault(analysis_id, set()).add(ws)

    def disconnect(self, analysis_id: str, ws: WebSocket) -> None:
        if analysis_id in self._channels:
            self._channels[analysis_id].discard(ws)

    async def emit(self, analysis_id: str, payload: dict) -> None:
        conns = list(self._channels.get(analysis_id, set()))
        for ws in conns:
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(analysis_id, ws)


broadcaster = AnalysisBroadcaster()
_cancel_flags: dict[str, asyncio.Event] = {}


def request_cancel(analysis_id: str) -> bool:
    ev = _cancel_flags.get(analysis_id)
    if ev:
        ev.set()
        return True
    return False


async def _update_job(analysis_id: str, status: str, stage: str, progress: int, error: str = "") -> None:
    with SessionLocal() as db:
        job = db.get(AnalysisJob, analysis_id)
        if job:
            job.status = status
            job.current_stage = stage
            job.progress_pct = progress
            job.error_message = error
            if status in ("COMPLETED", "CANCELLED", "FAILED"):
                job.completed_at = datetime.now(timezone.utc)
            db.commit()
    await broadcaster.emit(
        analysis_id,
        {
            "analysis_id": analysis_id,
            "status": status,
            "stage": stage,
            "progress_pct": progress,
            "error": error,
        },
    )


async def run_analysis_pipeline(
    analysis_id: str,
    submitted_input: str,
    platform_hint: str | None = None,
    benchmark_profile: NormalizedProfile | None = None,
) -> None:
    cancel_ev = asyncio.Event()
    _cancel_flags[analysis_id] = cancel_ev
    timeout = float(_get_setting("request_timeout_sec", "10"))
    max_retries = int(_get_setting("max_retries", "2"))
    enable_image = _get_setting("enable_image_hashing", "true").lower() == "true"
    enable_network = _get_setting("enable_network_cluster_check", "true").lower() == "true"

    try:
        await _update_job(analysis_id, "RUNNING", "PROFILE_VALIDATION", 15)
        if cancel_ev.is_set():
            await _update_job(analysis_id, "CANCELLED", "CANCELLED_BY_OPERATOR", 15)
            return

        if benchmark_profile is not None:
            profile = benchmark_profile
            unavailable = ["live_platform_api (offline benchmark fixture)"]
            warnings = ["OFFLINE_BENCHMARK: Synthetic fixture used for pipeline verification."]
        else:
            adapter = resolve_adapter(submitted_input, platform_hint)
            username, profile_url = adapter.validate_and_extract(submitted_input)

            await _update_job(analysis_id, "RUNNING", "DATA_COLLECTION", 35)
            result: CollectionResult | None = None
            for attempt in range(max_retries + 1):
                if cancel_ev.is_set():
                    await _update_job(analysis_id, "CANCELLED", "CANCELLED_BY_OPERATOR", 35)
                    return
                result = await adapter.collect(username, profile_url, timeout=timeout)
                if result.ok or not result.rate_limited or attempt == max_retries:
                    break
                await asyncio.sleep(1.0 * (attempt + 1))

            if not result or not result.ok or not result.profile:
                err_msg = (result.error if result else "Collection failed.") or "Collection failed."
                # Store INCONCLUSIVE record with unavailable fields rather than inventing data
                await _save_inconclusive(
                    analysis_id=analysis_id,
                    platform=adapter.platform,
                    username=username,
                    profile_url=profile_url,
                    unavailable=result.unavailable_fields if result else ["all_profile_fields"],
                    reason=err_msg,
                )
                await _update_job(analysis_id, "COMPLETED", "INCONCLUSIVE_UNAVAILABLE", 100, error=err_msg)
                log_audit("ANALYSIS_INCONCLUSIVE", target=f"{adapter.platform}:{username}", outcome="UNAVAILABLE", details=err_msg)
                return

            profile = result.profile
            unavailable = result.unavailable_fields
            warnings = result.warnings

        if cancel_ev.is_set():
            await _update_job(analysis_id, "CANCELLED", "CANCELLED_BY_OPERATOR", 50)
            return

        await _update_job(analysis_id, "RUNNING", "METADATA_AND_FEATURE_ANALYSIS", 60)
        meta_out = analyze_metadata(profile)
        follower_out = analyze_followers(profile)
        engagement_out = analyze_engagement(profile)
        behavior_out = analyze_behavior(profile)
        content_out = analyze_content(profile)
        image_out = await analyze_image(profile, enable_hashing=enable_image, timeout=min(timeout, 6.0))
        network_out = analyze_network(profile, image_phash=image_out.get("image_phash", ""), enabled=enable_network)

        if cancel_ev.is_set():
            await _update_job(analysis_id, "CANCELLED", "CANCELLED_BY_OPERATOR", 80)
            return

        await _update_job(analysis_id, "RUNNING", "ML_MODEL_INFERENCE", 85)
        module_outputs = {
            "metadata": meta_out,
            "follower": follower_out,
            "engagement": engagement_out,
            "behavioral": behavior_out,
            "content": content_out,
            "image": image_out,
            "network": network_out,
        }
        ml_out = ml_classifier.predict(module_outputs, unavailable_count=len(unavailable))

        evidence = []
        for mod in module_outputs.values():
            evidence.extend(mod.get("indicators", []))
        evidence.extend(warnings)

        with SessionLocal() as db:
            db.add(
                DetectionResult(
                    analysis_id=analysis_id,
                    platform=profile.platform,
                    username=profile.username,
                    profile_url=profile.profile_url,
                    classification=ml_out["classification"],
                    fraud_probability=ml_out["fraud_probability"],
                    model_confidence=ml_out["model_confidence"],
                    model_version=ml_out["model_version"],
                    image_phash=image_out.get("image_phash", ""),
                    normalized_profile_json=json.dumps(asdict(profile)),
                    module_scores_json=json.dumps(module_outputs),
                    feature_importance_json=json.dumps(ml_out["feature_importance"]),
                    evidence_json=json.dumps(evidence),
                    unavailable_fields_json=json.dumps(unavailable),
                )
            )
            db.commit()

        await _update_job(analysis_id, "COMPLETED", "ASSESSMENT_READY", 100)
        log_audit(
            "ANALYSIS_COMPLETED",
            target=f"{profile.platform}:{profile.username}",
            outcome=ml_out["classification"],
            details=f"prob={ml_out['fraud_probability']} conf={ml_out['model_confidence']}",
        )
    except Exception as exc:
        await _update_job(analysis_id, "FAILED", "PIPELINE_ERROR", 100, error=str(exc))
        log_audit("ANALYSIS_FAILED", target=submitted_input, outcome="ERROR", details=str(exc))
    finally:
        _cancel_flags.pop(analysis_id, None)


async def _save_inconclusive(
    analysis_id: str,
    platform: str,
    username: str,
    profile_url: str,
    unavailable: list[str],
    reason: str,
) -> None:
    empty_profile = NormalizedProfile(platform=platform, username=username, profile_url=profile_url)
    with SessionLocal() as db:
        db.add(
            DetectionResult(
                analysis_id=analysis_id,
                platform=platform,
                username=username,
                profile_url=profile_url,
                classification="INCONCLUSIVE",
                fraud_probability=0.5,
                model_confidence=0.15,
                model_version=ml_classifier.metrics["version"],
                image_phash="",
                normalized_profile_json=json.dumps(asdict(empty_profile)),
                module_scores_json=json.dumps({}),
                feature_importance_json=json.dumps(ml_classifier.metrics["feature_importance"]),
                evidence_json=json.dumps([reason]),
                unavailable_fields_json=json.dumps(unavailable),
            )
        )
        db.commit()


def create_analysis_id() -> str:
    return f"ARC-{uuid.uuid4().hex[:10].upper()}"
