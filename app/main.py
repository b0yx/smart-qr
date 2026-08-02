from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.config import settings
from app.middleware import SecurityHeadersMiddleware
from app.routers import (
    admin_router,
    applications_router,
    auth_router,
    health_router,
    landing_router,
    qr_router,
    redirect_router,
)
from app.security import AdminAuthenticationRequired

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
)

app.add_middleware(SecurityHeadersMiddleware, production=settings.is_production)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret_key,
    session_cookie="smart_qr_session",
    max_age=settings.session_max_age_seconds,
    same_site="lax",
    https_only=settings.is_production,
)


@app.exception_handler(AdminAuthenticationRequired)
def authentication_required_handler(
    request: Request,
    exc: AdminAuthenticationRequired,
) -> RedirectResponse:
    del request
    return RedirectResponse(
        exc.headers["Location"],
        status_code=status.HTTP_303_SEE_OTHER,
    )


app.include_router(auth_router)
app.include_router(health_router)

app.include_router(redirect_router)
app.include_router(qr_router)
app.include_router(landing_router)
app.include_router(applications_router)
app.include_router(admin_router)
app.mount(
    "/static",
    StaticFiles(directory=Path(__file__).resolve().parent / "static"),
    name="static",
)
