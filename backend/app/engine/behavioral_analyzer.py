from ..adapters.base import NormalizedProfile


def analyze_behavior(profile: NormalizedProfile) -> dict:
    posts = profile.recent_posts or []
    timestamps = sorted(float(p["created_utc"]) for p in posts if p.get("created_utc") is not None)
    burst_detected = False
    posts_per_day = None
    avg_interval_sec = None
    risk = 0.0
    indicators: list[str] = []

    if len(timestamps) >= 3:
        intervals = [timestamps[i + 1] - timestamps[i] for i in range(len(timestamps) - 1)]
        avg_interval_sec = round(sum(intervals) / len(intervals), 2)
        span_days = max((timestamps[-1] - timestamps[0]) / 86400.0, 1 / 24)
        posts_per_day = round(len(timestamps) / span_days, 2)
        short_bursts = sum(1 for dt in intervals if dt < 60.0)
        if short_bursts >= 3:
            burst_detected = True
            risk += 0.45
            indicators.append(f"Rapid automated-like burst ({short_bursts} posts < 60s apart).")
        if posts_per_day > 40:
            risk += 0.3
            indicators.append(f"High posting velocity ({posts_per_day} posts/day).")
    elif profile.posts_count is not None and profile.account_age_days and profile.account_age_days > 0:
        posts_per_day = round(profile.posts_count / profile.account_age_days, 2)
        if posts_per_day > 50:
            risk += 0.3
            indicators.append(f"Elevated lifetime posting rate ({posts_per_day} posts/day).")
    else:
        indicators.append("Insufficient post timestamps for behavioral burst analysis.")

    return {
        "module": "BEHAVIORAL_ANALYSIS",
        "risk_score": round(min(1.0, risk), 3),
        "posts_per_day": posts_per_day,
        "avg_interval_sec": avg_interval_sec,
        "burst_detected": burst_detected,
        "indicators": indicators,
    }
