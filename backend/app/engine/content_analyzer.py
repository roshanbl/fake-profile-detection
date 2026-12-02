import re
from ..adapters.base import NormalizedProfile

PROMO_PATTERNS = re.compile(r"(free\s+crypto|dm\s+for\s+promo|guaranteed\s+profit|click\s+link\s+in\s+bio|100%\s+legit)", re.I)


def analyze_content(profile: NormalizedProfile) -> dict:
    posts = profile.recent_posts or []
    texts = [str(p.get("text") or p.get("title") or "").strip().lower() for p in posts]
    texts = [t for t in texts if t]

    repetition_ratio = 0.0
    promo_hits = 0
    risk = 0.0
    indicators: list[str] = []

    if texts:
        unique = len(set(texts))
        repetition_ratio = round(1.0 - (unique / len(texts)), 3)
        if repetition_ratio > 0.35:
            risk += 0.45
            indicators.append(f"Repeated post/caption content ({repetition_ratio:.0%} duplicate texts).")
        promo_hits = sum(1 for t in texts if PROMO_PATTERNS.search(t))
        if promo_hits >= 2:
            risk += 0.35
            indicators.append(f"Detected {promo_hits} promotional/spam-like caption patterns.")
    else:
        indicators.append("No public post text available for content similarity analysis.")

    if PROMO_PATTERNS.search(profile.bio or ""):
        risk += 0.2
        indicators.append("Promotional/spam keywords present in profile bio.")

    return {
        "module": "CONTENT_ANALYSIS",
        "risk_score": round(min(1.0, risk), 3),
        "texts_analyzed": len(texts),
        "repetition_ratio": repetition_ratio,
        "promo_hits": promo_hits,
        "indicators": indicators,
    }
