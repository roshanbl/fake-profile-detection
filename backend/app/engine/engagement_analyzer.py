from ..adapters.base import NormalizedProfile


def analyze_engagement(profile: NormalizedProfile) -> dict:
    followers = profile.followers_count
    avg_likes = profile.avg_likes
    avg_comments = profile.avg_comments
    engagement_rate = None
    risk = 0.0
    indicators: list[str] = []

    if followers and followers > 0 and avg_likes is not None:
        interactions = avg_likes + (avg_comments or 0.0)
        engagement_rate = round(interactions / followers, 4)
        if followers > 10000 and engagement_rate < 0.001:
            risk += 0.4
            indicators.append(f"Suspiciously low engagement rate ({engagement_rate:.4f}) for follower count.")
        elif engagement_rate > 0.8 and followers > 500:
            risk += 0.3
            indicators.append(f"Unusually inflated engagement ratio ({engagement_rate:.2f}).")
    elif not profile.recent_posts:
        indicators.append("Engagement telemetry unavailable (no recent public posts collected).")

    return {
        "module": "ENGAGEMENT_ANALYSIS",
        "risk_score": round(min(1.0, risk), 3),
        "avg_likes": avg_likes,
        "avg_comments": avg_comments,
        "engagement_rate": engagement_rate,
        "indicators": indicators,
    }
