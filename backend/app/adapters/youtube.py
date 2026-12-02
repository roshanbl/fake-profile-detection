from datetime import datetime, timezone
from urllib.parse import urlparse
import httpx

from ..config import settings
from .base import AdapterCapability, CollectionResult, NormalizedProfile
from .interface import PlatformAdapter


class YouTubeAdapter(PlatformAdapter):
    platform = "youtube"
    display_name = "YouTube"
    domains = ("youtube.com", "www.youtube.com", "youtu.be")

    def _extract_username_from_url(self, url: str) -> str:
        parts = [p for p in urlparse(url).path.split("/") if p]
        if not parts:
            raise ValueError("Missing channel handle in YouTube URL.")
        if parts[0].startswith("@"):
            return parts[0].lstrip("@")
        if len(parts) >= 2 and parts[0] in ("c", "user", "channel"):
            return parts[1]
        return parts[0]

    def build_profile_url(self, username: str) -> str:
        return f"https://www.youtube.com/@{username}"

    def capability(self) -> AdapterCapability:
        configured = bool(settings.youtube_api_key)
        return AdapterCapability(
            platform=self.platform,
            display_name=self.display_name,
            supported_methods=["YouTube Data API v3 (when YOUTUBE_API_KEY configured)", "Public oEmbed metadata"],
            api_configured=configured,
            live_data_available=configured,
            notes="Uses official YouTube Data API v3 when YOUTUBE_API_KEY is configured."
            if configured
            else "YOUTUBE_API_KEY not configured; subscriber/video telemetry unavailable without API key.",
            unsupported_fields=["following_count"] if configured else ["all_channel_metrics (requires YOUTUBE_API_KEY)"],
        )

    async def collect(self, username: str, profile_url: str, timeout: float = 10.0) -> CollectionResult:
        if not settings.youtube_api_key:
            return CollectionResult(
                ok=False,
                unavailable_fields=["followers_count", "posts_count", "account_age_days", "recent_posts"],
                error="YouTube Data API v3 key (YOUTUBE_API_KEY) is not configured. Unavailable without authorized API key.",
            )
        api_url = "https://www.googleapis.com/youtube/v3/channels"
        params = {"part": "snippet,statistics", "forHandle": f"@{username}", "key": settings.youtube_api_key}
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
                res = await client.get(api_url, params=params)
                if res.status_code == 429:
                    return CollectionResult(ok=False, rate_limited=True, error="YouTube API quota/rate limit exceeded.")
                if res.status_code != 200:
                    return CollectionResult(ok=False, error=f"YouTube API returned HTTP {res.status_code}.")
                items = res.json().get("items", [])
                if not items:
                    return CollectionResult(ok=False, error=f"YouTube channel '@{username}' not found.")
                ch = items[0]
                snip = ch.get("snippet", {})
                stats = ch.get("statistics", {})
                pub = snip.get("publishedAt")
                age_days = None
                if pub:
                    dt = datetime.fromisoformat(pub.replace("Z", "+00:00"))
                    age_days = max(0, (datetime.now(timezone.utc) - dt).days)
                profile = NormalizedProfile(
                    platform=self.platform,
                    username=username,
                    display_name=snip.get("title", username),
                    profile_url=profile_url,
                    bio=snip.get("description", ""),
                    avatar_url=(snip.get("thumbnails", {}).get("high", {}) or {}).get("url", ""),
                    account_created_at=pub,
                    account_age_days=age_days,
                    followers_count=int(stats["subscriberCount"]) if "subscriberCount" in stats else None,
                    posts_count=int(stats["videoCount"]) if "videoCount" in stats else None,
                    raw_metadata={"view_count": stats.get("viewCount")},
                )
                return CollectionResult(ok=True, profile=profile, unavailable_fields=["following_count"])
        except httpx.TimeoutException:
            return CollectionResult(ok=False, error="YouTube API request timed out.")
        except Exception as exc:
            return CollectionResult(ok=False, error=f"YouTube collection error: {exc}")
