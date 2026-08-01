from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse

from app.config import settings
from app.security import (
    clear_admin_session,
    establish_admin_session,
    require_admin,
    validate_csrf_token,
)
from app.services.authentication import AuthenticationService
from app.templating import templates

router = APIRouter(tags=["Authentication"])

Username = Annotated[str, Form(max_length=255)]
Password = Annotated[str, Form(max_length=1024)]
CsrfToken = Annotated[str, Form()]


@router.get("/login", response_class=HTMLResponse, include_in_schema=False)
def show_login(request: Request, next: str = "/dashboard") -> HTMLResponse:
    if request.session.get("admin_authenticated") is True:
        return RedirectResponse(_safe_next_path(next), status.HTTP_303_SEE_OTHER)
    return _render_login(request, next_path=_safe_next_path(next))


@router.post("/login", response_class=HTMLResponse, include_in_schema=False)
def login(
    request: Request,
    username: Username,
    password: Password,
    csrf_token: CsrfToken,
    next: str = Form(default="/dashboard"),
) -> HTMLResponse:
    validate_csrf_token(request, csrf_token)
    authenticated = AuthenticationService(
        username=settings.admin_username,
        password_hash=settings.admin_password_hash,
    ).authenticate(username, password)
    if not authenticated:
        return _render_login(
            request,
            next_path=_safe_next_path(next),
            error="Invalid username or password.",
            response_status=status.HTTP_401_UNAUTHORIZED,
        )

    establish_admin_session(request)
    return RedirectResponse(_safe_next_path(next), status.HTTP_303_SEE_OTHER)


@router.post("/logout", include_in_schema=False)
def logout(request: Request, csrf_token: CsrfToken) -> RedirectResponse:
    require_admin(request)
    validate_csrf_token(request, csrf_token)
    clear_admin_session(request)
    return RedirectResponse("/login", status.HTTP_303_SEE_OTHER)


def _safe_next_path(value: str) -> str:
    parsed = urlsplit(value)
    if (
        value.startswith("//")
        or parsed.scheme
        or parsed.netloc
        or not parsed.path.startswith("/")
    ):
        return "/dashboard"
    return parsed.path + (f"?{parsed.query}" if parsed.query else "")


def _render_login(
    request: Request,
    *,
    next_path: str,
    error: str | None = None,
    response_status: int = status.HTTP_200_OK,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"next_path": next_path, "error": error},
        status_code=response_status,
        headers={"Cache-Control": "no-store"},
    )
