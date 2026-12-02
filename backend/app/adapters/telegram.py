import httpx
from ..config import settings
from .base import AdapterCapability, CollectionResult, NormalizedProfile
from .interface import PlatformAdapter


class TelegramAdapter(PlatformAdapter):
    platform = "telegram"
    display_name = "Telegram"
    domains = ("t.me", "telegram.me")

    def build_profile_url(self, username: str) -> str:
        return f"https://t.me/{username}"

    def capability(self) -> AdapterCapability:
        configured = bool(settings.telegram_bot_token)
        return AdapterCapability(
            platform=self.platform,
            display_name=self.display_name,
            supported_methods=["Telegram Bot API getChat/getChatMemberCount (when TELEGRAM_BOT_TOKEN configured)"],
            api_configured=configured,
            live_data_available=configured,
            notes="Official Telegram Bot API getChat supports public channels/supergroups when TELEGRAM_BOT_TOKEN is configured.",
            unsupported_fields=["following_count", "account_created_at"] if configured else ["all_chat_metrics (requires TELEGRAM_BOT_TOKEN)"],
        )

    async def collect(self, username: str, profile_url: str, timeout: float = 10.0) -> CollectionResult:
        if not settings.telegram_bot_token:
            return CollectionResult(
                ok=False,
                unavailable_fields=["followers_count", "bio", "recent_posts"],
                error="Telegram Bot API token (TELEGRAM_BOT_TOKEN) is not configured. Unavailable without authorized Bot API token.",
            )
        base = f"https://api.telegram.org/bot{settings.telegram_bot_token}"
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
                res = await client.get(f"{base}/getChat", params={"chat_id": f"@{username}"})
                if res.status_code == 429:
                    return CollectionResult(ok=False, rate_limited=True, error="Telegram Bot API rate limit reached.")
                if res.status_code != 200 or not res.json().get("ok"):
                    return CollectionResult(ok=False, error=f"Telegram getChat failed for '@{username}' (private user or invalid handle).")
                chat = res.json()["result"]
                count_res = await client.get(f"{base}/getChatMemberCount", params={"chat_id": f"@{username}"})
                members = count_res.json().get("result") if count_res.status_code == 200 else None
                profile = NormalizedProfile(
                    platform=self.platform,
                    username=chat.get("username", username),
                    display_name=chat.get("title") or chat.get("first_name") or username,
                    profile_url=profile_url,
                    bio=chat.get("description") or chat.get("bio") or "",
                    followers_count=members,
                )
                return CollectionResult(ok=True, profile=profile, unavailable_fields=["following_count", "account_created_at", "recent_posts"])
        except Exception as exc:
            return CollectionResult(ok=False, error=f"Telegram collection error: {exc}")
