import httpx
from ..config import settings
from .base import AdapterCapability, CollectionResult
from .interface import PlatformAdapter


class InstagramAdapter(PlatformAdapter):
    platform = "instagram"
    display_name = "Instagram"
    domains = ("instagram.com", "www.instagram.com")

    def capability(self) -> AdapterCapability:
        configured = bool(settings.instagram_access_token)
        return AdapterCapability(
            platform=self.platform,
            display_name=self.display_name,
            supported_methods=["Meta Instagram Graph API (Business Discovery when INSTAGRAM_ACCESS_TOKEN configured)"],
            api_configured=configured,
            live_data_available=configured,
            notes="Uses official Instagram Graph API when configured; private profiles and scraping are not bypassed.",
            unsupported_fields=[] if configured else ["followers_count", "following_count", "posts_count", "bio", "recent_posts"],
        )

    async def collect(self, username: str, profile_url: str, timeout: float = 10.0) -> CollectionResult:
        if not settings.instagram_access_token:
            return CollectionResult(
                ok=False,
                unavailable_fields=["followers_count", "following_count", "posts_count", "bio", "recent_posts"],
                error="Instagram Graph API token (INSTAGRAM_ACCESS_TOKEN) is not configured. Profile data unavailable without authorized API access.",
            )
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
                res = await client.get(
                    "https://graph.facebook.com/v19.0/me",
                    params={"access_token": settings.instagram_access_token},
                )
                if res.status_code == 429:
                    return CollectionResult(ok=False, rate_limited=True, error="Instagram Graph API rate limit reached.")
                if res.status_code != 200:
                    return CollectionResult(ok=False, error=f"Instagram Graph API returned HTTP {res.status_code}.")
                return CollectionResult(
                    ok=False,
                    error="Instagram Business Discovery requires an IG Business Account ID configured alongside the token.",
                )
        except Exception as exc:
            return CollectionResult(ok=False, error=f"Instagram collection error: {exc}")
