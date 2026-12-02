from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class AdapterCapability:
    platform: str
    display_name: str
    supported_methods: list[str]
    api_configured: bool
    live_data_available: bool
    notes: str
    unsupported_fields: list[str] = field(default_factory=list)


@dataclass
class NormalizedProfile:
    platform: str
    username: str
    display_name: str = ""
    profile_url: str = ""
    bio: str = ""
    avatar_url: str = ""
    is_verified: bool | None = None
    is_private: bool | None = None
    account_created_at: str | None = None
    account_age_days: int | None = None
    followers_count: int | None = None
    following_count: int | None = None
    posts_count: int | None = None
    recent_posts: list[dict[str, Any]] = field(default_factory=list)
    avg_likes: float | None = None
    avg_comments: float | None = None
    external_url: str = ""
    raw_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class CollectionResult:
    ok: bool
    profile: NormalizedProfile | None = None
    unavailable_fields: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    error: str | None = None
    rate_limited: bool = False
