from datetime import datetime, timezone
import httpx

from ..config import settings
from .base import AdapterCapability, CollectionResult, NormalizedProfile
from .interface import PlatformAdapter


class XTwitterAdapter(PlatformAdapter):
    platform = "x"
    display_name = "X / Twitter"
    domains = ("x.com", "www.x.com", "twitter.com", "www.twitter.com")

    def build_profile_url(self, username: str) -> str:
        return f"https://x.com/{username}"

    def capability(self) -> AdapterCapability:
        configured = bool(settings.x_bearer_token)
        return AdapterCapability(
            platform=self.platform,
            display_name=self.display_name,
            supported_methods=["X API v2 (/2/users/by/username/{username}) when X_BEARER_TOKEN configured"],
            api_configured=configured,
            live_data_available=configured,
            notes="Uses official X API v2 Bearer Token when configured.",
            unsupported_fields=[] if configured else ["followers_count", "following_count", "posts_count", "account_created_at"],
        )

    async def collect(self, username: str, profile_url: str, timeout: float = 10.0) -> CollectionResult:
        if not settings.x_bearer_token:
            return CollectionResult(
                ok=False,
                unavailable_fields=["followers_count", "following_count", "posts_count", "account_created_at"],
                error="X API v2 Bearer Token (X_BEARER_TOKEN) is not configured. Unavailable without authorized API access.",
            )
        url = f"https://api.twitter.com/2/users/by/username/{username}"
        params = {"user.fields": "created_at,description,public_metrics,verified,profile_image_url,protected"}
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
                res = await client.get(url, params=params, headers={"Authorization": f"Bearer {settings.x_bearer_token}"})
                if res.status_code == 429:
                    return CollectionResult(ok=False, rate_limited=True, error="X API rate limit reached (429).")
                if res.status_code != 200:
                    return CollectionResult(ok=False, error=f"X API returned HTTP {res.status_code}.")
                u = res.json().get("data")
                if not u:
                    return CollectionResult(ok=False, error=f"X user '@{username}' not found.")
                pm = u.get("public_metrics", {})
                created = u.get("created_at")
                age_days = None
                if created:
                    dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
                    age_days = max(0, (datetime.now(timezone.utc) - dt).days)
                profile = NormalizedProfile(
                    platform=self.platform,
                    username=u.get("username", username),
                    display_name=u.get("name", username),
                    profile_url=profile_url,
                    bio=u.get("description", ""),
                    avatar_url=u.get("profile_image_url", ""),
                    is_verified=bool(u.get("verified")),
                    is_private=bool(u.get("protected")),
                    account_created_at=created,
                    account_age_days=age_days,
                    followers_count=pm.get("followers_count"),
                    following_count=pm.get("following_count"),
                    posts_count=pm.get("tweet_count"),
                )
                return CollectionResult(ok=True, profile=profile, unavailable_fields=["recent_posts"])
        except Exception as exc:
            return CollectionResult(ok=False, error=f"X collection error: {exc}")
