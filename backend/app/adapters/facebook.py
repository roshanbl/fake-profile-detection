import httpx
from ..config import settings
from .base import AdapterCapability, CollectionResult
from .interface import PlatformAdapter


class FacebookAdapter(PlatformAdapter):
    platform = "facebook"
    display_name = "Facebook"
    domains = ("facebook.com", "www.facebook.com", "fb.com")

    def capability(self) -> AdapterCapability:
        configured = bool(settings.facebook_access_token)
        return AdapterCapability(
            platform=self.platform,
            display_name=self.display_name,
            supported_methods=["Meta Graph API (when FACEBOOK_ACCESS_TOKEN configured)"],
            api_configured=configured,
            live_data_available=configured,
            notes="Official Meta Graph API required; unauthorized scraping and login bypass are prohibited.",
            unsupported_fields=[] if configured else ["followers_count", "following_count", "posts_count", "bio", "recent_posts"],
        )

    async def collect(self, username: str, profile_url: str, timeout: float = 10.0) -> CollectionResult:
        if not settings.facebook_access_token:
            return CollectionResult(
                ok=False,
                unavailable_fields=["followers_count", "following_count", "posts_count", "bio", "recent_posts"],
                error="Facebook Graph API token (FACEBOOK_ACCESS_TOKEN) is not configured. Unavailable without authorized API access.",
            )
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
                res = await client.get(
                    f"https://graph.facebook.com/v19.0/{username}",
                    params={"fields": "id,name,about,followers_count", "access_token": settings.facebook_access_token},
                )
                if res.status_code == 429:
                    return CollectionResult(ok=False, rate_limited=True, error="Facebook Graph API rate limit reached.")
                if res.status_code != 200:
                    return CollectionResult(ok=False, error=f"Facebook Graph API returned HTTP {res.status_code}.")
                return CollectionResult(ok=False, error="Facebook public page/profile requires approved Graph API permissions.")
        except Exception as exc:
            return CollectionResult(ok=False, error=f"Facebook collection error: {exc}")
