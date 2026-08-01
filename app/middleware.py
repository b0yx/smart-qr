import secrets
from collections.abc import Callable


class SecurityHeadersMiddleware:
    """Apply browser security controls consistently to every response."""

    _CSP_DIRECTIVES = (
        "default-src 'self'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
        "object-src 'none'",
        "img-src 'self' https: data:",
        "font-src 'self'",
        "connect-src 'self'",
    )

    def __init__(self, app: Callable, *, production: bool) -> None:
        self.app = app
        self._production = production

    async def __call__(self, scope: dict, receive: Callable, send: Callable) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        nonce = secrets.token_urlsafe(24)
        scope.setdefault("state", {})["csp_nonce"] = nonce
        content_security_policy = self._content_security_policy(scope["path"], nonce)

        async def send_with_headers(message: dict) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.extend(
                    (
                        (b"x-frame-options", b"DENY"),
                        (b"x-content-type-options", b"nosniff"),
                        (b"referrer-policy", b"strict-origin-when-cross-origin"),
                        (
                            b"content-security-policy",
                            content_security_policy.encode("ascii"),
                        ),
                    )
                )
                if self._production:
                    headers.append(
                        (
                            b"strict-transport-security",
                            b"max-age=31536000; includeSubDomains",
                        )
                    )
                message["headers"] = headers
            await send(message)

        await self.app(scope, receive, send_with_headers)

    def _content_security_policy(self, path: str, nonce: str) -> str:
        if path in {"/docs", "/redoc"}:
            return "; ".join(
                (
                    *self._CSP_DIRECTIVES,
                    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net",
                    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net",
                )
            )
        return "; ".join(
            (
                *self._CSP_DIRECTIVES,
                "style-src 'self'",
                f"script-src 'self' 'nonce-{nonce}'",
            )
        )
