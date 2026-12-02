from abc import ABC, abstractmethod
import re
from urllib.parse import urlparse

from ..security import validate_external_url, validate_username_input
from .base import AdapterCapability, CollectionResult


class PlatformAdapter(ABC):
    platform: str = ""
    display_name: str = ""
    domains: tuple[str, ...] = ()

    def matches_url(self, url: str) -> bool:
        try:
            host = (urlparse(url).hostname or "").lower()
        except Exception:
            return False
        return any(host == d or host.endswith(f".{d}") for d in self.domains)

    def validate_and_extract(self, submitted: str) -> tuple[str, str]:
        raw = (submitted or "").strip()
        if raw.startswith("http://") or raw.startswith("https://"):
            safe_url = validate_external_url(raw)
            if not self.matches_url(safe_url):
                raise ValueError(f"URL does not belong to {self.display_name}.")
            username = self._extract_username_from_url(safe_url)
            return validate_username_input(username), safe_url
        username = validate_username_input(raw)
        return username, self.build_profile_url(username)

    def _extract_username_from_url(self, url: str) -> str:
        path = urlparse(url).path.strip("/")
        if not path:
            raise ValueError(f"Missing profile handle in {self.display_name} URL.")
        seg = path.split("/")[0].lstrip("@")
        return re.sub(r"[^A-Za-z0-9_.-]", "", seg)

    def build_profile_url(self, username: str) -> str:
        return f"https://{self.domains[0]}/{username}"

    @abstractmethod
    def capability(self) -> AdapterCapability:
        ...

    @abstractmethod
    async def collect(self, username: str, profile_url: str, timeout: float = 10.0) -> CollectionResult:
        ...
