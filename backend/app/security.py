import ipaddress
import re
import socket
import time
from collections import defaultdict, deque
from urllib.parse import urlparse


ALLOWED_SCHEMES = {"http", "https"}
BLOCKED_HOSTNAMES = {"localhost", "127.0.0.1", "0.0.0.0", "::1", "metadata.google.internal"}
USERNAME_RE = re.compile(r"^@?[A-Za-z0-9_.-]{1,64}$")


class SecurityValidationError(ValueError):
    """Raised when a submitted URL or identifier fails SSRF or input validation."""


def _is_unsafe_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_external_url(url: str, resolve_dns: bool = False) -> str:
    raw = (url or "").strip()
    if not raw or len(raw) > 512:
        raise SecurityValidationError("URL must be between 1 and 512 characters.")
    parsed = urlparse(raw)
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise SecurityValidationError("Only http and https URLs are permitted.")
    host = (parsed.hostname or "").lower()
    if not host or host in BLOCKED_HOSTNAMES or host.endswith(".local") or host.endswith(".internal"):
        raise SecurityValidationError("Target host is blocked by SSRF policy.")
    # Reject raw IP literals that are private/loopback/link-local
    ip_obj = None
    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        ip_obj = None
    if ip_obj is not None and _is_unsafe_ip(host):
        raise SecurityValidationError("Target IP address is blocked by SSRF policy.")

    if resolve_dns:
        try:
            infos = socket.getaddrinfo(host, None)
            for info in infos:
                addr = info[4][0]
                if _is_unsafe_ip(addr):
                    raise SecurityValidationError("Resolved target IP is blocked by SSRF policy.")
        except socket.gaierror as exc:
            raise SecurityValidationError(f"Unable to resolve target host: {exc}") from exc

    return raw


def validate_username_input(username: str) -> str:
    cleaned = (username or "").strip()
    if not USERNAME_RE.match(cleaned):
        raise SecurityValidationError("Invalid username format.")
    return cleaned.lstrip("@")


def mask_secret(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 6:
        return "******"
    return f"{value[:3]}***{value[-3:]}"


class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int = 30, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> bool:
        now = time.monotonic()
        q = self._hits[key]
        while q and now - q[0] > self.window_seconds:
            q.popleft()
        if len(q) >= self.max_requests:
            return False
        q.append(now)
        return True
