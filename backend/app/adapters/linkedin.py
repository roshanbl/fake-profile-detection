from urllib.parse import urlparse
import httpx

from ..config import settings
from .base import AdapterCapability, CollectionResult
from .interface import PlatformAdapter


class LinkedInAdapter(PlatformAdapter):
    platform = "linkedin"
    display_name = "LinkedIn"
    domains = ("linkedin.com", "www.linkedin.com")

    def _extract_username_from_url(self, url: str) -> str:
        parts = [p for p in urlparse(url).path.split("/") if p]
        if len(parts) >= 2 and parts[0] in ("in", "company"):
            return parts[1]
        if parts:
            return parts[0]
        raise ValueError("Missing profile slug in LinkedIn URL.")

    def build_profile_url(self, username: str) -> str:
        return f"https://www.linkedin.com/in/{username}"

    def capability(self) -> AdapterCapability:
        configured = bool(settings.linkedin_access_token)
        return AdapterCapability(
            platform=self.platform,
            display_name=self.display_name,
            supported_methods=["LinkedIn Marketing/Profile API (when LINKEDIN_ACCESS_TOKEN configured)"],
            api_configured=configured,
            live_data_available=configured,
            notes="Official LinkedIn OAuth API required; anti-scraping/authwall bypass is strictly prohibited.",
            unsupported_fields=["followers_count", "following_count", "posts_count", "bio", "recent_posts"],
        )

    async def collect(self, username: str, profile_url: str, timeout: float = 10.0) -> CollectionResult:
        if not settings.linkedin_access_token:
            return CollectionResult(
                ok=False,
                unavailable_fields=["followers_count", "following_count", "posts_count", "bio", "recent_posts"],
                error="LinkedIn API token (LINKEDIN_ACCESS_TOKEN) is not configured. Unavailable without authorized API access.",
            )
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
                res = await client.get(
                    "https://api.linkedin.com/v2/me",
                    headers={"Authorization": f"Bearer {settings.linkedin_access_token}"},
                )
                if res.status_code == 429:
                    return CollectionResult(ok=False, rate_limited=True, error="LinkedIn API rate limit reached.")
                if res.status_code != 200:
                    return CollectionResult(ok=False, error=f"LinkedIn API returned HTTP {res.status_code}.")
                return CollectionResult(ok=False, error="LinkedIn API restricts lookup of third-party member profiles without partner approval.")
        except Exception as exc:
            return CollectionResult(ok=False, error=f"LinkedIn collection error: {exc}")
