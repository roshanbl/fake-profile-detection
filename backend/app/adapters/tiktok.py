import httpx
from ..config import settings
from .base import AdapterCapability, CollectionResult
from .interface import PlatformAdapter


class TikTokAdapter(PlatformAdapter):
    platform = "tiktok"
    display_name = "TikTok"
    domains = ("tiktok.com", "www.tiktok.com")

    def build_profile_url(self, username: str) -> str:
        return f"https://www.tiktok.com/@{username}"

    def capability(self) -> AdapterCapability:
        configured = bool(settings.tiktok_access_token)
        return AdapterCapability(
            platform=self.platform,
            display_name=self.display_name,
            supported_methods=["TikTok Research/Display API (when TIKTOK_ACCESS_TOKEN configured)"],
            api_configured=configured,
            live_data_available=configured,
            notes="Official TikTok API token required for profile metrics; scraping/CAPTCHA bypass is prohibited.",
            unsupported_fields=[] if configured else ["followers_count", "following_count", "posts_count", "recent_posts"],
        )

    async def collect(self, username: str, profile_url: str, timeout: float = 10.0) -> CollectionResult:
        if not settings.tiktok_access_token:
            return CollectionResult(
                ok=False,
                unavailable_fields=["followers_count", "following_count", "posts_count", "recent_posts"],
                error="TikTok API token (TIKTOK_ACCESS_TOKEN) is not configured. Unavailable without authorized API access.",
            )
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
                res = await client.get(
                    "https://open.tiktokapis.com/v2/user/info/",
                    headers={"Authorization": f"Bearer {settings.tiktok_access_token}"},
                )
                if res.status_code == 429:
                    return CollectionResult(ok=False, rate_limited=True, error="TikTok API rate limit exceeded.")
                if res.status_code != 200:
                    return CollectionResult(ok=False, error=f"TikTok API returned HTTP {res.status_code}.")
                return CollectionResult(ok=False, error="TikTok user query requires Research API approval for arbitrary usernames.")
        except Exception as exc:
            return CollectionResult(ok=False, error=f"TikTok collection error: {exc}")
