from __future__ import annotations

import hmac
import secrets
from urllib.parse import quote

from fastapi import Form, HTTPException, Request, status

_AUTHENTICATED_KEY = "admin_authenticated"
_CSRF_KEY = "csrf_token"


class AdminAuthenticationRequired(HTTPException):
    """Signal that an administrator must log in before continuing."""

    def __init__(self, request_path: str) -> None:
        next_path = quote(request_path, safe="/")
        super().__init__(
            status_code=status.HTTP_303_SEE_OTHER,
            detail="Administrator authentication required",
            headers={"Location": f"/login?next={next_path}"},
        )


def require_admin(request: Request) -> None:
    """FastAPI dependency protecting all internal administration routes."""
    if request.session.get(_AUTHENTICATED_KEY) is not True:
        raise AdminAuthenticationRequired(request.url.path)


def get_csrf_token(request: Request) -> str:
    """Return the request session's CSRF token, creating one when necessary."""
    token = request.session.get(_CSRF_KEY)
    if not isinstance(token, str):
        token = secrets.token_urlsafe(32)
        request.session[_CSRF_KEY] = token
    return token


def validate_csrf_token(request: Request, csrf_token: str = Form()) -> None:
    """Reject state-changing requests without the session-bound CSRF token."""
    expected = request.session.get(_CSRF_KEY)
    if not isinstance(expected, str) or not hmac.compare_digest(expected, csrf_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid CSRF token",
        )


def establish_admin_session(request: Request) -> None:
    request.session.clear()
    request.session[_AUTHENTICATED_KEY] = True
    get_csrf_token(request)


def clear_admin_session(request: Request) -> None:
    request.session.clear()
