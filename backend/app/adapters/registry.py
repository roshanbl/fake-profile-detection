from .base import AdapterCapability
from .facebook import FacebookAdapter
from .instagram import InstagramAdapter
from .interface import PlatformAdapter
from .linkedin import LinkedInAdapter
from .reddit import RedditAdapter
from .telegram import TelegramAdapter
from .tiktok import TikTokAdapter
from .x_twitter import XTwitterAdapter
from .youtube import YouTubeAdapter

ADAPTERS: dict[str, PlatformAdapter] = {
    "instagram": InstagramAdapter(),
    "facebook": FacebookAdapter(),
    "x": XTwitterAdapter(),
    "tiktok": TikTokAdapter(),
    "linkedin": LinkedInAdapter(),
    "youtube": YouTubeAdapter(),
    "reddit": RedditAdapter(),
    "telegram": TelegramAdapter(),
}


def resolve_adapter(submitted: str, platform_hint: str | None = None) -> PlatformAdapter:
    raw = (submitted or "").strip()
    if raw.startswith("http://") or raw.startswith("https://"):
        for adapter in ADAPTERS.values():
            if adapter.matches_url(raw):
                return adapter
        raise ValueError("Unsupported social media URL domain.")

    if platform_hint:
        key = platform_hint.strip().lower()
        if key in ("twitter", "x/twitter"):
            key = "x"
        if key in ADAPTERS:
            return ADAPTERS[key]
    raise ValueError("Specify a valid profile URL or select a supported platform.")


def list_capabilities() -> list[AdapterCapability]:
    return [adapter.capability() for adapter in ADAPTERS.values()]
