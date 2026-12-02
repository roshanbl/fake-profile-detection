from io import BytesIO
import httpx
import numpy as np
from PIL import Image

from ..adapters.base import NormalizedProfile
from ..database import DetectionResult, SessionLocal
from ..security import SecurityValidationError, validate_external_url


def compute_dhash(img: Image.Image, hash_size: int = 8) -> str:
    gray = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    arr = np.asarray(gray, dtype=np.int16)
    diff = arr[:, 1:] > arr[:, :-1]
    bits = "".join("1" if v else "0" for v in diff.flatten())
    return f"{int(bits, 2):0{hash_size * hash_size // 4}x}"


def hamming_distance_hex(h1: str, h2: str) -> int:
    if not h1 or not h2 or len(h1) != len(h2):
        return 64
    return bin(int(h1, 16) ^ int(h2, 16)).count("1")


async def analyze_image(profile: NormalizedProfile, enable_hashing: bool = True, timeout: float = 6.0) -> dict:
    if not profile.avatar_url:
        return {
            "module": "IMAGE_INTELLIGENCE",
            "risk_score": 0.15,
            "image_phash": "",
            "duplicate_matches": [],
            "metadata": {},
            "indicators": ["No profile photograph URL available for perceptual hash analysis."],
        }

    if not enable_hashing:
        return {
            "module": "IMAGE_INTELLIGENCE",
            "risk_score": 0.0,
            "image_phash": "",
            "duplicate_matches": [],
            "metadata": {"avatar_url": profile.avatar_url},
            "indicators": ["Image perceptual hashing disabled by system configuration."],
        }

    phash = ""
    meta: dict = {}
    duplicates: list[dict] = []
    indicators: list[str] = []
    risk = 0.0

    try:
        safe_url = validate_external_url(profile.avatar_url)
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
            res = await client.get(safe_url)
            if res.status_code == 200 and len(res.content) <= 5_000_000:
                img = Image.open(BytesIO(res.content))
                phash = compute_dhash(img)
                meta = {"format": img.format, "width": img.width, "height": img.height, "mode": img.mode}
    except SecurityValidationError as exc:
        indicators.append(f"Avatar URL blocked by SSRF guard: {exc}")
    except Exception:
        indicators.append("Unable to fetch or decode profile photograph for perceptual hashing.")

    if phash:
        with SessionLocal() as db:
            rows = db.query(DetectionResult).filter(DetectionResult.image_phash != "").all()
            for r in rows:
                if r.username.lower() == profile.username.lower() and r.platform == profile.platform:
                    continue
                dist = hamming_distance_hex(phash, r.image_phash)
                if dist <= 6:
                    duplicates.append({
                        "analysis_id": r.analysis_id,
                        "platform": r.platform,
                        "username": r.username,
                        "hamming_distance": dist,
                    })
        if duplicates:
            risk += 0.45
            indicators.append(f"Perceptually similar profile image found on {len(duplicates)} other archived account(s).")

    return {
        "module": "IMAGE_INTELLIGENCE",
        "risk_score": round(min(1.0, risk), 3),
        "image_phash": phash,
        "duplicate_matches": duplicates,
        "metadata": meta,
        "indicators": indicators,
    }
