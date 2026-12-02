import asyncio
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import json
import time
from typing import Any

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .adapters.base import NormalizedProfile
from .adapters.registry import list_capabilities, resolve_adapter
from .config import settings
from .database import (
    DEFAULT_SETTINGS,
    AnalysisJob,
    AuditLog,
    DetectionResult,
    ModelVersion,
    SessionLocal,
    SystemSetting,
    init_db,
)
from .engine.ml_classifier import ml_classifier
from .engine.pipeline import (
    broadcaster,
    create_analysis_id,
    log_audit,
    request_cancel,
    run_analysis_pipeline,
)
from .security import SecurityValidationError, SlidingWindowRateLimiter, mask_secret


rate_limiter = SlidingWindowRateLimiter(max_requests=settings.rate_limit_per_minute, window_seconds=60)


class AnalyzeRequestIn(BaseModel):
    target: str = Field(min_length=1, max_length=512)
    platform: str | None = None


class BenchmarkRequestIn(BaseModel):
    scenario: str = Field(default="suspicious", pattern="^(genuine|suspicious)$")


class SettingsUpdateIn(BaseModel):
    retention_days: int | None = Field(default=None, ge=1, le=3650)
    rate_limit_per_minute: int | None = Field(default=None, ge=5, le=300)
    request_timeout_sec: float | None = Field(default=None, ge=2.0, le=60.0)
    max_retries: int | None = Field(default=None, ge=0, le=5)
    enable_image_hashing: bool | None = None
    enable_network_cluster_check: bool | None = None


class ApiKeysUpdateIn(BaseModel):
    instagram_access_token: str | None = None
    facebook_access_token: str | None = None
    x_bearer_token: str | None = None
    tiktok_access_token: str | None = None
    linkedin_access_token: str | None = None
    youtube_api_key: str | None = None
    telegram_bot_token: str | None = None
    reddit_user_agent: str | None = None


class CustomMockProfileIn(BaseModel):
    platform: str = "instagram"
    username: str = Field(min_length=1, max_length=64)
    bio: str = ""
    followers_count: int = Field(default=15, ge=0)
    following_count: int = Field(default=1800, ge=0)
    posts_count: int = Field(default=120, ge=0)
    account_age_days: int = Field(default=5, ge=0)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    ml_classifier.ensure_persisted()
    yield


app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _serialize_result(r: DetectionResult) -> dict[str, Any]:
    return {
        "analysis_id": r.analysis_id,
        "platform": r.platform,
        "username": r.username,
        "profile_url": r.profile_url,
        "classification": r.classification,
        "fraud_probability": r.fraud_probability,
        "model_confidence": r.model_confidence,
        "model_version": r.model_version,
        "image_phash": r.image_phash,
        "normalized_profile": json.loads(r.normalized_profile_json or "{}"),
        "module_scores": json.loads(r.module_scores_json or "{}"),
        "feature_importance": json.loads(r.feature_importance_json or "{}"),
        "evidence": json.loads(r.evidence_json or "[]"),
        "unavailable_fields": json.loads(r.unavailable_fields_json or "[]"),
        "created_at": r.created_at.isoformat() if r.created_at else "",
    }


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "app": settings.app_name, "version": settings.app_version, "mode": "DETECTION_ONLY"}


@app.get("/api/dashboard")
def dashboard() -> dict[str, Any]:
    with SessionLocal() as db:
        results = db.query(DetectionResult).order_by(DetectionResult.created_at.desc()).all()
        jobs = db.query(AnalysisJob).order_by(AnalysisJob.created_at.desc()).limit(10).all()
        caps = list_capabilities()

    counts = {"GENUINE INDICATORS": 0, "SUSPICIOUS": 0, "INCONCLUSIVE": 0}
    by_platform: dict[str, int] = {}
    for r in results:
        counts[r.classification] = counts.get(r.classification, 0) + 1
        by_platform[r.platform] = by_platform.get(r.platform, 0) + 1

    return {
        "total_analyses": len(results),
        "classification_counts": counts,
        "by_platform": by_platform,
        "active_platforms": sum(1 for c in caps if c.live_data_available),
        "total_platforms": len(caps),
        "model_version": ml_classifier.metrics["version"],
        "recent_jobs": [
            {
                "analysis_id": j.analysis_id,
                "platform": j.platform,
                "username": j.username,
                "status": j.status,
                "current_stage": j.current_stage,
                "progress_pct": j.progress_pct,
                "is_benchmark": j.is_benchmark,
                "created_at": j.created_at.isoformat() if j.created_at else "",
            }
            for j in jobs
        ],
    }


@app.post("/api/analyze")
async def start_analysis(payload: AnalyzeRequestIn, request: Request) -> dict[str, Any]:
    client_ip = request.client.host if request.client else "local"
    if not rate_limiter.check(client_ip):
        log_audit("RATE_LIMIT_HIT", target=payload.target, outcome="BLOCKED")
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again shortly.")

    try:
        adapter = resolve_adapter(payload.target, payload.platform)
        username, profile_url = adapter.validate_and_extract(payload.target)
    except (SecurityValidationError, ValueError) as exc:
        log_audit("INPUT_VALIDATION_FAILED", target=payload.target, outcome="REJECTED", details=str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    analysis_id = create_analysis_id()
    with SessionLocal() as db:
        db.add(
            AnalysisJob(
                analysis_id=analysis_id,
                submitted_input=profile_url,
                platform=adapter.platform,
                username=username,
                status="QUEUED",
                current_stage="QUEUED",
                progress_pct=5,
                is_benchmark=False,
            )
        )
        db.commit()

    log_audit("ANALYSIS_STARTED", target=f"{adapter.platform}:{username}", details=f"id={analysis_id}")
    asyncio.create_task(run_analysis_pipeline(analysis_id, profile_url, adapter.platform))
    return {"analysis_id": analysis_id, "platform": adapter.platform, "username": username, "status": "QUEUED"}


@app.post("/api/analyze/benchmark")
async def start_benchmark_analysis(payload: BenchmarkRequestIn) -> dict[str, Any]:
    now = time.time()
    if payload.scenario == "genuine":
        profile = NormalizedProfile(
            platform="reddit",
            username="archive_verified_researcher",
            display_name="Dr. Elena Vance",
            profile_url="https://www.reddit.com/user/archive_verified_researcher",
            bio="Independent cybersecurity & OSINT researcher documenting public telemetry.",
            avatar_url="",
            is_verified=True,
            account_age_days=1240,
            followers_count=4820,
            following_count=310,
            posts_count=142,
            avg_likes=85.0,
            avg_comments=14.0,
            recent_posts=[
                {"text": "Published notes on DNS telemetry anomalies.", "created_utc": now - 86400 * 6},
                {"text": "Comparing BGP route leak datasets from Q3.", "created_utc": now - 86400 * 3},
                {"text": "Open-source pcap parser benchmark update.", "created_utc": now - 86400},
            ],
        )
    else:
        profile = NormalizedProfile(
            platform="instagram",
            username="promo_bot_99887766",
            display_name="promo_bot_99887766",
            profile_url="https://www.instagram.com/promo_bot_99887766",
            bio="free crypto guaranteed profit click link in bio",
            avatar_url="",
            is_verified=False,
            account_age_days=4,
            followers_count=12,
            following_count=1950,
            posts_count=210,
            avg_likes=1.0,
            avg_comments=0.0,
            recent_posts=[
                {"text": "Free crypto guaranteed profit! Click link in bio", "created_utc": now - 120},
                {"text": "Free crypto guaranteed profit! Click link in bio", "created_utc": now - 95},
                {"text": "Free crypto guaranteed profit! Click link in bio", "created_utc": now - 60},
                {"text": "Free crypto guaranteed profit! Click link in bio", "created_utc": now - 30},
            ],
        )

    analysis_id = create_analysis_id()
    with SessionLocal() as db:
        db.add(
            AnalysisJob(
                analysis_id=analysis_id,
                submitted_input=profile.profile_url,
                platform=profile.platform,
                username=profile.username,
                status="QUEUED",
                current_stage="BENCHMARK_QUEUED",
                progress_pct=5,
                is_benchmark=True,
            )
        )
        db.commit()

    await run_analysis_pipeline(analysis_id, profile.profile_url, profile.platform, benchmark_profile=profile)
    return {"analysis_id": analysis_id, "scenario": payload.scenario, "status": "COMPLETED", "is_benchmark": True}


@app.post("/api/analyze/{analysis_id}/cancel")
async def cancel_analysis(analysis_id: str) -> dict[str, Any]:
    cancelled = request_cancel(analysis_id)
    log_audit("ANALYSIS_CANCEL_REQUESTED", target=analysis_id, outcome="CANCELLED" if cancelled else "NOT_RUNNING")
    return {"analysis_id": analysis_id, "cancel_requested": cancelled}


@app.get("/api/jobs/{analysis_id}")
def get_job(analysis_id: str) -> dict[str, Any]:
    with SessionLocal() as db:
        job = db.get(AnalysisJob, analysis_id)
        if not job:
            raise HTTPException(status_code=404, detail="Analysis job not found.")
        return {
            "analysis_id": job.analysis_id,
            "platform": job.platform,
            "username": job.username,
            "status": job.status,
            "current_stage": job.current_stage,
            "progress_pct": job.progress_pct,
            "error_message": job.error_message,
            "is_benchmark": job.is_benchmark,
            "created_at": job.created_at.isoformat() if job.created_at else "",
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
        }


@app.get("/api/results")
def list_results(platform: str | None = None, classification: str | None = None) -> list[dict[str, Any]]:
    with SessionLocal() as db:
        q = db.query(DetectionResult)
        if platform and platform != "ALL":
            q = q.filter(DetectionResult.platform == platform.lower())
        if classification and classification != "ALL":
            q = q.filter(DetectionResult.classification == classification)
        rows = q.order_by(DetectionResult.created_at.desc()).limit(200).all()
        return [_serialize_result(r) for r in rows]


@app.get("/api/results/{analysis_id}")
def get_result(analysis_id: str) -> dict[str, Any]:
    with SessionLocal() as db:
        row = db.query(DetectionResult).filter(DetectionResult.analysis_id == analysis_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="Detection result not found.")
        return _serialize_result(row)


@app.get("/api/results/{analysis_id}/export.json")
def export_result_json(analysis_id: str) -> JSONResponse:
    data = get_result(analysis_id)
    log_audit("DOSSIER_EXPORTED", target=analysis_id)
    return JSONResponse(
        content=data,
        headers={"Content-Disposition": f'attachment; filename="{analysis_id}-dossier.json"'},
    )


@app.delete("/api/history/purge")
def purge_history(days: int | None = None) -> dict[str, Any]:
    with SessionLocal() as db:
        if days is None:
            deleted_res = db.query(DetectionResult).delete()
            deleted_jobs = db.query(AnalysisJob).delete()
        else:
            cutoff = datetime.now(timezone.utc) - timedelta(days=days)
            deleted_res = db.query(DetectionResult).filter(DetectionResult.created_at < cutoff).delete()
            deleted_jobs = db.query(AnalysisJob).filter(AnalysisJob.created_at < cutoff).delete()
        db.commit()
    log_audit("RETENTION_PURGE", details=f"days={days} results={deleted_res} jobs={deleted_jobs}")
    return {"deleted_results": deleted_res, "deleted_jobs": deleted_jobs}


@app.get("/api/model/performance")
def model_performance() -> dict[str, Any]:
    with SessionLocal() as db:
        versions = db.query(ModelVersion).order_by(ModelVersion.created_at.desc()).all()
    return {
        "active_model": ml_classifier.metrics,
        "versions": [
            {
                "version": v.version,
                "algorithm": v.algorithm,
                "accuracy": v.accuracy,
                "precision": v.precision_score,
                "recall": v.recall_score,
                "f1": v.f1_score,
                "training_samples": v.training_samples,
                "created_at": v.created_at.isoformat() if v.created_at else "",
            }
            for v in versions
        ],
    }


@app.get("/api/platforms")
def platform_integrations() -> list[dict[str, Any]]:
    return [asdict(c) for c in list_capabilities()]


@app.get("/api/settings")
def get_settings() -> dict[str, str]:
    with SessionLocal() as db:
        rows = db.query(SystemSetting).all()
        return {r.key: r.value for r in rows}


@app.put("/api/settings")
def update_settings(payload: SettingsUpdateIn) -> dict[str, str]:
    updates = {
        k: ("true" if v else "false") if isinstance(v, bool) else str(v)
        for k, v in payload.model_dump(exclude_none=True).items()
    }
    with SessionLocal() as db:
        for k, v in updates.items():
            row = db.get(SystemSetting, k)
            if row:
                row.value = v
                row.updated_at = datetime.now(timezone.utc)
            else:
                db.add(SystemSetting(key=k, value=v))
        db.commit()
        rows = db.query(SystemSetting).all()
        if "rate_limit_per_minute" in updates:
            rate_limiter.max_requests = int(updates["rate_limit_per_minute"])
        log_audit("SYSTEM_CONFIG_UPDATED", details=json.dumps(updates))
        return {r.key: r.value for r in rows}


@app.get("/api/audit-logs")
def get_audit_logs() -> list[dict[str, Any]]:
    with SessionLocal() as db:
        rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(200).all()
        return [
            {
                "id": r.id,
                "action": r.action,
                "actor": r.actor,
                "target": r.target,
                "outcome": r.outcome,
                "details": r.details,
                "created_at": r.created_at.isoformat() if r.created_at else "",
            }
            for r in rows
        ]


@app.websocket("/ws/analysis/{analysis_id}")
async def ws_analysis(websocket: WebSocket, analysis_id: str) -> None:
    await broadcaster.connect(analysis_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        broadcaster.disconnect(analysis_id, websocket)


@app.delete("/api/results/{analysis_id}")
def delete_result(analysis_id: str) -> dict[str, Any]:
    with SessionLocal() as db:
        deleted_r = db.query(DetectionResult).filter(DetectionResult.analysis_id == analysis_id).delete()
        deleted_j = db.query(AnalysisJob).filter(AnalysisJob.analysis_id == analysis_id).delete()
        db.commit()
    if deleted_r == 0 and deleted_j == 0:
        raise HTTPException(status_code=404, detail="Dossier not found.")
    log_audit("DOSSIER_DELETED", target=analysis_id)
    return {"deleted": analysis_id}


@app.post("/api/admin/mock-profile")
async def admin_inject_mock_profile(payload: CustomMockProfileIn) -> dict[str, Any]:
    now = time.time()
    profile = NormalizedProfile(
        platform=payload.platform.lower(),
        username=payload.username.strip(),
        display_name=payload.username.strip(),
        profile_url=f"https://{payload.platform.lower()}.com/{payload.username.strip()}",
        bio=payload.bio,
        account_age_days=payload.account_age_days,
        followers_count=payload.followers_count,
        following_count=payload.following_count,
        posts_count=payload.posts_count,
        avg_likes=2.0,
        avg_comments=0.0,
        recent_posts=[
            {"text": payload.bio or "Mock sample post", "created_utc": now - 90},
            {"text": payload.bio or "Mock sample post", "created_utc": now - 60},
            {"text": payload.bio or "Mock sample post", "created_utc": now - 30},
        ],
    )
    analysis_id = create_analysis_id()
    with SessionLocal() as db:
        db.add(
            AnalysisJob(
                analysis_id=analysis_id,
                submitted_input=profile.profile_url,
                platform=profile.platform,
                username=profile.username,
                status="QUEUED",
                current_stage="ADMIN_MOCK_QUEUED",
                progress_pct=5,
                is_benchmark=True,
            )
        )
        db.commit()
    await run_analysis_pipeline(analysis_id, profile.profile_url, profile.platform, benchmark_profile=profile)
    return {"analysis_id": analysis_id, "status": "COMPLETED"}


@app.get("/api/admin/api-keys")
def get_api_keys() -> dict[str, Any]:
    fields = (
        "instagram_access_token",
        "facebook_access_token",
        "x_bearer_token",
        "tiktok_access_token",
        "linkedin_access_token",
        "youtube_api_key",
        "telegram_bot_token",
        "reddit_user_agent",
    )
    return {
        f: {
            "configured": bool(getattr(settings, f, "")),
            "masked": getattr(settings, f, "") if f == "reddit_user_agent" else mask_secret(getattr(settings, f, "")),
        }
        for f in fields
    }


@app.put("/api/admin/api-keys")
def update_api_keys(payload: ApiKeysUpdateIn) -> dict[str, Any]:
    for k, v in payload.model_dump(exclude_none=True).items():
        if v.strip() != "":
            setattr(settings, k, v.strip())
    log_audit("ADMIN_API_KEYS_UPDATED", target="platform_credentials")
    return get_api_keys()


@app.post("/api/admin/factory-reset")
def admin_factory_reset() -> dict[str, Any]:
    with SessionLocal() as db:
        deleted_results = db.query(DetectionResult).delete()
        deleted_jobs = db.query(AnalysisJob).delete()
        deleted_logs = db.query(AuditLog).delete()
        db.query(SystemSetting).delete()
        for k, v in DEFAULT_SETTINGS.items():
            db.add(SystemSetting(key=k, value=v))
        db.commit()
    log_audit("FACTORY_RESET", details=f"results={deleted_results} jobs={deleted_jobs} logs={deleted_logs}")
    return {"status": "reset", "deleted_results": deleted_results, "deleted_jobs": deleted_jobs}
