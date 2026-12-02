import json
from ..adapters.base import NormalizedProfile
from ..database import DetectionResult, SessionLocal


def analyze_network(profile: NormalizedProfile, image_phash: str = "", enabled: bool = True) -> dict:
    if not enabled:
        return {
            "module": "NETWORK_ANALYSIS",
            "risk_score": 0.0,
            "shared_clusters": [],
            "indicators": ["Network cluster analysis disabled by system configuration."],
        }

    clusters: list[dict] = []
    indicators: list[str] = []
    bio_norm = (profile.bio or "").strip().lower()

    with SessionLocal() as db:
        rows = db.query(DetectionResult).order_by(DetectionResult.created_at.desc()).limit(200).all()
        for r in rows:
            if r.username.lower() == profile.username.lower() and r.platform == profile.platform:
                continue
            reasons: list[str] = []
            try:
                norm = json.loads(r.normalized_profile_json)
            except Exception:
                norm = {}
            other_bio = (norm.get("bio") or "").strip().lower()
            if bio_norm and len(bio_norm) >= 20 and bio_norm == other_bio:
                reasons.append("identical_bio")
            if image_phash and r.image_phash and image_phash == r.image_phash:
                reasons.append("identical_avatar_phash")
            if reasons:
                clusters.append({
                    "analysis_id": r.analysis_id,
                    "platform": r.platform,
                    "username": r.username,
                    "shared_attributes": reasons,
                })

    risk = min(1.0, len(clusters) * 0.3)
    if clusters:
        indicators.append(f"Public attribute overlap detected with {len(clusters)} archived profile(s).")
    else:
        indicators.append("No shared public attribute clusters found in archive.")

    return {
        "module": "NETWORK_ANALYSIS",
        "risk_score": round(risk, 3),
        "shared_clusters": clusters,
        "indicators": indicators,
    }
