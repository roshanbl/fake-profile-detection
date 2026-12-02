from datetime import datetime, timezone
from urllib.parse import urlparse
import httpx

from ..config import settings
from .base import AdapterCapability, CollectionResult, NormalizedProfile
from .interface import PlatformAdapter


class RedditAdapter(PlatformAdapter):
    platform = "reddit"
    display_name = "Reddit"
    domains = ("reddit.com", "www.reddit.com", "old.reddit.com")

    def _extract_username_from_url(self, url: str) -> str:
        parts = [p for p in urlparse(url).path.split("/") if p]
        if len(parts) >= 2 and parts[0].lower() in ("user", "u"):
            return parts[1]
        if parts:
            return parts[0]
        raise ValueError("Unable to extract Reddit username from URL.")

    def build_profile_url(self, username: str) -> str:
        return f"https://www.reddit.com/user/{username}"

    def capability(self) -> AdapterCapability:
        return AdapterCapability(
            platform=self.platform,
            display_name=self.display_name,
            supported_methods=["Reddit Public User JSON API (/user/{username}/about.json, /submitted.json)"],
            api_configured=True,
            live_data_available=True,
            notes="Authorized public JSON endpoints with rate-limit handling; no authentication bypass.",
            unsupported_fields=["following_count", "private_messages"],
        )

    async def collect(self, username: str, profile_url: str, timeout: float = 10.0) -> CollectionResult:
        headers = {"User-Agent": settings.reddit_user_agent}
        about_url = f"https://www.reddit.com/user/{username}/about.json"
        posts_url = f"https://www.reddit.com/user/{username}/submitted.json?limit=15"
        unavailable = ["following_count"]
        warnings: list[str] = []

        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
                about_res = await client.get(about_url, headers=headers)
                if about_res.status_code == 429:
                    return CollectionResult(ok=False, rate_limited=True, error="Reddit rate limit reached (429).")
                if about_res.status_code == 404:
                    return CollectionResult(ok=False, error=f"Reddit profile '{username}' not found (404).")
                if about_res.status_code != 200:
                    return CollectionResult(ok=False, error=f"Reddit returned HTTP {about_res.status_code}.")

                data = about_res.json().get("data", {})
                if data.get("is_suspended"):
                    warnings.append("Reddit account is marked as suspended.")

                created_utc = data.get("created_utc")
                created_iso = None
                age_days = None
                if created_utc:
                    dt = datetime.fromtimestamp(float(created_utc), tz=timezone.utc)
                    created_iso = dt.isoformat()
                    age_days = max(0, (datetime.now(timezone.utc) - dt).days)

                recent_posts: list[dict] = []
                avg_likes = None
                avg_comments = None
                posts_res = await client.get(posts_url, headers=headers)
                if posts_res.status_code == 200:
                    children = posts_res.json().get("data", {}).get("children", [])
                    scores = []
                    comments = []
                    for ch in children:
                        p = ch.get("data", {})
                        scores.append(float(p.get("score", 0)))
                        comments.append(float(p.get("num_comments", 0)))
                        recent_posts.append({
                            "title": p.get("title", ""),
                            "text": p.get("selftext", "") or p.get("title", ""),
                            "created_utc": p.get("created_utc"),
                            "score": p.get("score", 0),
                            "num_comments": p.get("num_comments", 0),
                        })
                    if scores:
                        avg_likes = round(sum(scores) / len(scores), 2)
                        avg_comments = round(sum(comments) / len(comments), 2)
                else:
                    unavailable.append("recent_posts")

                sub = data.get("subreddit") or {}
                profile = NormalizedProfile(
                    platform=self.platform,
                    username=data.get("name", username),
                    display_name=sub.get("title", "") or data.get("name", username),
                    profile_url=profile_url,
                    bio=sub.get("public_description", "") or "",
                    avatar_url=(data.get("icon_img") or "").split("?")[0],
                    is_verified=bool(data.get("verified")),
                    is_private=False,
                    account_created_at=created_iso,
                    account_age_days=age_days,
                    followers_count=sub.get("subscribers"),
                    following_count=None,
                    posts_count=len(recent_posts) if recent_posts else None,
                    recent_posts=recent_posts,
                    avg_likes=avg_likes,
                    avg_comments=avg_comments,
                    raw_metadata={
                        "total_karma": data.get("total_karma"),
                        "link_karma": data.get("link_karma"),
                        "comment_karma": data.get("comment_karma"),
                        "has_verified_email": data.get("has_verified_email"),
                    },
                )
                return CollectionResult(ok=True, profile=profile, unavailable_fields=unavailable, warnings=warnings)
        except httpx.TimeoutException:
            return CollectionResult(ok=False, error="Reddit API request timed out.")
        except Exception as exc:
            return CollectionResult(ok=False, error=f"Reddit collection error: {exc}")
