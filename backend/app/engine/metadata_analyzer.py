import re
from ..adapters.base import NormalizedProfile


def analyze_metadata(profile: NormalizedProfile) -> dict:
    username = profile.username or ""
    bio = (profile.bio or "").strip()
    digits = sum(c.isdigit() for c in username)
    digit_ratio = digits / max(len(username), 1)
    has_avatar = bool(profile.avatar_url)
    has_bio = len(bio) >= 10
    has_display_name = bool(profile.display_name and profile.display_name.lower() != username.lower())

    completeness_items = [has_avatar, has_bio, has_display_name, profile.account_age_days is not None]
    completeness = round(sum(completeness_items) / len(completeness_items), 3)

    risk = 0.0
    indicators: list[str] = []
    if digit_ratio > 0.4:
        risk += 0.25
        indicators.append(f"High numeric ratio in username ({digit_ratio:.0%}).")
    if re.search(r"(.)\1{3,}", username):
        risk += 0.15
        indicators.append("Repeated character pattern in username.")
    if not has_avatar:
        risk += 0.2
        indicators.append("Default or missing profile photograph.")
    if not has_bio:
        risk += 0.15
        indicators.append("Sparse or missing profile biography.")
    if profile.account_age_days is not None and profile.account_age_days < 30:
        risk += 0.25
        indicators.append(f"Recently created account ({profile.account_age_days} days old).")

    return {
        "module": "PROFILE_METADATA",
        "risk_score": round(min(1.0, risk), 3),
        "completeness": completeness,
        "digit_ratio": round(digit_ratio, 3),
        "account_age_days": profile.account_age_days,
        "has_avatar": has_avatar,
        "has_bio": has_bio,
        "indicators": indicators,
    }
