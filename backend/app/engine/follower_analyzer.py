from ..adapters.base import NormalizedProfile


def analyze_followers(profile: NormalizedProfile) -> dict:
    followers = profile.followers_count
    following = profile.following_count
    ratio = None
    risk = 0.0
    indicators: list[str] = []

    if followers is not None and following is not None:
        ratio = round(followers / max(following, 1), 3)
        if following > 500 and ratio < 0.15:
            risk += 0.45
            indicators.append(f"Mass-following pattern (following {following}, ratio {ratio}).")
        elif followers == 0 and following > 50:
            risk += 0.35
            indicators.append("Zero followers while following multiple accounts.")
    elif followers is not None and followers < 5 and (profile.posts_count or 0) > 20:
        risk += 0.25
        indicators.append("High post volume with minimal audience.")
    else:
        indicators.append("Follower/following ratio partially unavailable from platform API.")

    return {
        "module": "FOLLOWER_ANALYSIS",
        "risk_score": round(min(1.0, risk), 3),
        "followers_count": followers,
        "following_count": following,
        "follower_following_ratio": ratio,
        "indicators": indicators,
    }
