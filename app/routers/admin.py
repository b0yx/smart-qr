from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.security import require_admin, validate_csrf_token
from app.services.admin_settings import (
    AdminSettingsPersistenceError,
    AdminSettingsPreview,
    AdminSettingsService,
    InvalidAdminSettingsError,
)
from app.services.analytics import AnalyticsService
from app.services.dashboard import DashboardService
from app.services.system_information import SystemInformationService
from app.templating import templates

router = APIRouter(tags=["Admin"], dependencies=[Depends(require_admin)])

DatabaseSession = Annotated[Session, Depends(get_db)]
CompanyName = Annotated[str, Form(max_length=255)]
CompanyLogoUrl = Annotated[str, Form(max_length=2048)]
QrSize = Annotated[int, Form()]
ErrorCorrection = Annotated[str, Form(max_length=1)]
CsrfProtection = Annotated[None, Depends(validate_csrf_token)]


@router.get("/", include_in_schema=False)
def redirect_to_dashboard() -> RedirectResponse:
    return RedirectResponse(url="/dashboard", status_code=status.HTTP_302_FOUND)


@router.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
def show_dashboard(request: Request, session: DatabaseSession) -> HTMLResponse:
    overview = DashboardService(
        session=session,
        public_base_url=str(settings.public_base_url),
    ).get_overview()
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"overview": overview},
        headers={"Cache-Control": "no-store"},
    )


@router.get("/analytics", response_class=HTMLResponse, include_in_schema=False)
def show_analytics(request: Request, session: DatabaseSession) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="analytics.html",
        context={"overview": AnalyticsService(session).get_overview()},
        headers={"Cache-Control": "no-store"},
    )


@router.get("/settings", response_class=HTMLResponse, include_in_schema=False)
def show_settings(
    request: Request,
    session: DatabaseSession,
    notice: str = "",
) -> HTMLResponse:
    service = AdminSettingsService(session)
    values = service.get(
        company_name=settings.company_name,
        company_logo_url=(
            str(settings.company_logo_url) if settings.company_logo_url else None
        ),
    )
    return _render_settings(
        request,
        values,
        service=service,
        notice="Settings saved successfully." if notice == "saved" else None,
    )


@router.post("/settings", response_class=HTMLResponse, include_in_schema=False)
def save_settings(
    request: Request,
    csrf: CsrfProtection,
    session: DatabaseSession,
    company_name: CompanyName,
    company_logo_url: CompanyLogoUrl,
    qr_size: QrSize,
    error_correction: ErrorCorrection,
) -> HTMLResponse:
    del csrf
    service = AdminSettingsService(session)
    try:
        values = service.update(
            company_name=company_name,
            company_logo_url=company_logo_url,
            qr_size=qr_size,
            error_correction=error_correction,
        )
    except InvalidAdminSettingsError as exc:
        values = AdminSettingsPreview(
            company_name=company_name,
            company_logo_url=company_logo_url,
            qr_size=qr_size,
            error_correction=error_correction,
        )
        return _render_settings(
            request,
            values,
            service=service,
            error=str(exc),
            response_status=status.HTTP_400_BAD_REQUEST,
        )

    except AdminSettingsPersistenceError as exc:
        values = AdminSettingsPreview(
            company_name=company_name,
            company_logo_url=company_logo_url,
            qr_size=qr_size,
            error_correction=error_correction,
        )
        return _render_settings(
            request,
            values,
            service=service,
            error=str(exc),
            response_status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return RedirectResponse(
        url="/settings?notice=saved",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/about", response_class=HTMLResponse, include_in_schema=False)
def show_about(request: Request) -> HTMLResponse:
    information = SystemInformationService().get(
        application_version=settings.app_version,
        deployment_environment=settings.deployment_environment,
    )
    return templates.TemplateResponse(
        request=request,
        name="about.html",
        context={"information": information},
        headers={"Cache-Control": "no-store"},
    )


def _render_settings(
    request: Request,
    values: AdminSettingsPreview,
    service: AdminSettingsService,
    *,
    notice: str | None = None,
    error: str | None = None,
    response_status: int = status.HTTP_200_OK,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="settings.html",
        context={
            "values": values,
            "qr_sizes": service.QR_SIZES,
            "error_correction_levels": service.ERROR_CORRECTION_LEVELS,
            "notice": notice,
            "error": error,
        },
        status_code=response_status,
        headers={"Cache-Control": "no-store"},
    )
