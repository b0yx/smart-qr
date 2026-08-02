import asyncio
import json

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.requests import Request
from starlette.responses import PlainTextResponse

from app.middleware import SecurityHeadersMiddleware
from app.models.smart_link import SmartLink
from app.routers.admin import router as admin_router
from app.routers.applications import router as applications_router
from app.routers.health import health
from app.routers.qr import generate_smart_link_qr
from app.routers.redirect import redirect_smart_link
from app.security import (
    AdminAuthenticationRequired,
    establish_admin_session,
    get_csrf_token,
    require_admin,
    validate_csrf_token,
)
from app.services.authentication import AuthenticationService

ANDROID_URL = "https://play.google.com/store/apps/details?id=com.example.mobile"
IOS_URL = "https://apps.apple.com/app/id123456789"


def test_password_authentication_and_session() -> None:
    service = AuthenticationService("admin", "correct horse battery staple")

    assert service.authenticate("admin", "correct horse battery staple") is True
    assert service.authenticate("admin", "wrong") is False
    request = _request("/dashboard", session={})
    with pytest.raises(AdminAuthenticationRequired):
        require_admin(request)
    establish_admin_session(request)
    require_admin(request)


def test_plaintext_password_is_supported_for_local_development() -> None:
    service = AuthenticationService("admin", "admin")

    assert service.authenticate("admin", "admin") is True
    assert service.authenticate("admin", "wrong") is False


def test_all_admin_routers_require_authentication() -> None:
    for router in (admin_router, applications_router):
        assert any(
            dependency.dependency is require_admin for dependency in router.dependencies
        )


def test_csrf_tokens_are_session_bound() -> None:
    request = _request("/applications", method="POST", session={})
    token = get_csrf_token(request)

    validate_csrf_token(request, token)
    with pytest.raises(HTTPException) as exc_info:
        validate_csrf_token(request, "invalid")

    assert exc_info.value.status_code == 403


def test_inactive_redirect_and_qr_both_return_gone(session: Session) -> None:
    _insert_application(session, active=False)

    with pytest.raises(HTTPException) as redirect_error:
        redirect_smart_link(
            request=_request("/d/company-app"),
            slug="company-app",
            session=session,
            user_agent="Mozilla/5.0 (Linux; Android 14; Mobile)",
        )
    with pytest.raises(HTTPException) as qr_error:
        generate_smart_link_qr("company-app", session)

    assert redirect_error.value.status_code == 410
    assert qr_error.value.status_code == 410


def test_desktop_redirects_to_manual_landing_page(session: Session) -> None:
    _insert_application(session)

    response = redirect_smart_link(
        request=_request("/d/company-app"),
        slug="company-app",
        session=session,
        user_agent="Mozilla/5.0 (X11; Linux x86_64)",
    )

    assert response.status_code == 302
    assert response.headers["location"] == "/l/company-app"


def test_qr_uses_conditional_http_cache(session: Session) -> None:
    _insert_application(session)
    response = generate_smart_link_qr("company-app", session)
    cached = generate_smart_link_qr(
        "company-app",
        session,
        if_none_match=response.headers["etag"],
    )

    assert "must-revalidate" in response.headers["cache-control"]
    assert cached.status_code == 304
    assert cached.body == b""


def test_health_checks_database(session: Session) -> None:
    response = health(session)

    assert response.status_code == 200
    assert json.loads(response.body) == {"status": "healthy"}


def test_health_reports_database_failure() -> None:
    class FailingSession:
        def execute(self, statement: object) -> None:
            del statement
            raise SQLAlchemyError("database unavailable")

    response = health(FailingSession())

    assert response.status_code == 503
    assert json.loads(response.body) == {"status": "unhealthy"}


def test_security_headers_include_hsts_only_in_production() -> None:
    async def endpoint(scope: dict, receive: object, send: object) -> None:
        response = PlainTextResponse("ok")
        await response(scope, receive, send)

    development_headers = asyncio.run(_middleware_headers(endpoint, production=False))
    production_headers = asyncio.run(_middleware_headers(endpoint, production=True))

    assert development_headers["x-frame-options"] == "DENY"
    assert development_headers["x-content-type-options"] == "nosniff"
    assert "frame-ancestors 'none'" in development_headers["content-security-policy"]
    assert "strict-transport-security" not in development_headers
    assert "max-age=31536000" in production_headers["strict-transport-security"]


async def _middleware_headers(endpoint: object, *, production: bool) -> dict[str, str]:
    messages: list[dict] = []

    async def receive() -> dict:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict) -> None:
        messages.append(message)

    middleware = SecurityHeadersMiddleware(endpoint, production=production)
    await middleware(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": [],
            "state": {},
        },
        receive,
        send,
    )
    start = next(
        message for message in messages if message["type"] == "http.response.start"
    )
    return {key.decode(): value.decode() for key, value in start["headers"]}


def _insert_application(session: Session, *, active: bool = True) -> None:
    session.add(
        SmartLink(
            slug="company-app",
            name="Company App",
            description="Internal application",
            app_icon_url=None,
            android_url=ANDROID_URL,
            ios_url=IOS_URL,
            is_active=active,
        )
    )
    session.commit()


def _request(
    path: str,
    *,
    method: str = "GET",
    session: dict | None = None,
) -> Request:
    scope = {
        "type": "http",
        "method": method,
        "scheme": "https",
        "server": ("testserver", 443),
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": [],
        "client": ("203.0.113.10", 54321),
    }
    if session is not None:
        scope["session"] = session
    return Request(scope)
