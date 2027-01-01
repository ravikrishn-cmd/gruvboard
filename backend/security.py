"""Request checks that protect the unauthenticated API.

- Unknown Host names are rejected, which stops DNS rebinding.
- State-changing requests need a custom header, which a cross-site page cannot send.
- State-changing requests must come straight to loopback. Anything that arrives through the
  reverse proxy is read-only, because the proxied domain has no login.
"""

from __future__ import annotations

from collections.abc import Iterable

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

CONTROL_HEADER = "x-gruvboard"
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
PROXY_HEADERS = ("x-forwarded-for", "x-forwarded-host", "forwarded")


def request_host(headers: Headers) -> str:
    """Host header without its port, lower-cased."""
    host = headers.get("host", "").strip().lower()
    if host.startswith("["):
        return host[1:].partition("]")[0]
    return host.partition(":")[0]


def controls_allowed(headers: Headers) -> bool:
    """True when the request was made directly to this machine, not through a proxy."""
    return request_host(headers) in LOOPBACK_HOSTS and not any(h in headers for h in PROXY_HEADERS)


class RequestGuard:
    """ASGI middleware. Reads the extra allowed hosts from `app.state.allowed_hosts`."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            headers = Headers(scope=scope)
            extra_hosts = getattr(scope["app"].state, "allowed_hosts", ())
            if reason := self._rejection(scope["method"], headers, extra_hosts):
                await JSONResponse({"detail": reason}, status_code=403)(scope, receive, send)
                return
        await self.app(scope, receive, send)

    @staticmethod
    def _rejection(method: str, headers: Headers, extra_hosts: Iterable[str]) -> str | None:
        host = request_host(headers)
        if host not in LOOPBACK_HOSTS and host not in {h.lower() for h in extra_hosts}:
            return "Unknown host. Add it to allowed_hosts in config.toml."
        if method in SAFE_METHODS:
            return None
        if CONTROL_HEADER not in headers:
            return "Missing X-GruvBoard header"
        if not controls_allowed(headers):
            return "Service controls only work on the machine running GruvBoard"
        return None
