from types import MappingProxyType
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, status
from fastapi import Path as PathParam
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.security import require_admin, validate_csrf_token
from app.services.analytics import (
    AnalyticsService,
    ApplicationAnalyticsNotFoundError,
)
from app.services.application_management import (
    ApplicationManagementService,
    ApplicationNotFoundError,
    ApplicationPersistenceError,
)
from app.services.smart_link_creator import (
    DuplicateApplicationNameError,
    InvalidApplicationNameError,
)
from app.services.store_url_validator import InvalidStoreUrlError
from app.templating import templates

router = APIRouter(tags=["Applications"], dependencies=[Depends(require_admin)])

DatabaseSession = Annotated[Session, Depends(get_db)]
ApplicationId = Annotated[int, PathParam(gt=0)]
ApplicationName = Annotated[str, Form(max_length=255)]
StoreUrl = Annotated[str, Form(max_length=2048)]
SearchQuery = Annotated[str, Query(max_length=255)]
PageNumber = Annotated[int, Query(ge=1)]
PerPage = Annotated[int, Query(ge=1, le=100)]
CsrfProtection = Annotated[None, Depends(validate_csrf_token)]

_NOTICES = MappingProxyType(
    {
        "created": "Application created successfully.",
        "updated": "Application updated successfully.",
        "deleted": "Application deleted successfully.",
    }
)


@router.get(
    "/applications",
    response_class=HTMLResponse,
    include_in_schema=False,
)
def list_applications(
    request: Request,
    session: DatabaseSession,
    search: SearchQuery = "",
    page: PageNumber = 1,
    per_page: PerPage = 25,
    notice: str = "",
) -> HTMLResponse:
    return _render_page(
        request=request,
        service=_service(session),
        session=session,
        search=search,
        page=page,
        per_page=per_page,
        notice=_NOTICES.get(notice),
    )


@router.post(
    "/applications",
    response_class=HTMLResponse,
    include_in_schema=False,
)
def create_application(
    request: Request,
    csrf: CsrfProtection,
    session: DatabaseSession,
    name: ApplicationName,
    android_url: StoreUrl,
    ios_url: StoreUrl,
) -> HTMLResponse:
    del csrf
    service = _service(session)
    try:
        service.create(name, android_url, ios_url)
    except (
        DuplicateApplicationNameError,
        InvalidApplicationNameError,
        InvalidStoreUrlError,
    ) as exc:
        return _render_page(
            request=request,
            service=service,
            session=session,
            error=str(exc),
            open_dialog="create",
            form_values={
                "name": name,
                "android_url": android_url,
                "ios_url": ios_url,
            },
            response_status=status.HTTP_400_BAD_REQUEST,
        )
    except ApplicationPersistenceError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    return RedirectResponse(
        url="/applications?notice=created",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post(
    "/applications/{application_id}/edit",
    response_class=HTMLResponse,
    include_in_schema=False,
)
def edit_application(
    request: Request,
    csrf: CsrfProtection,
    application_id: ApplicationId,
    session: DatabaseSession,
    name: ApplicationName,
    android_url: StoreUrl,
    ios_url: StoreUrl,
) -> HTMLResponse:
    del csrf
    service = _service(session)
    try:
        service.update(application_id, name, android_url, ios_url)
    except ApplicationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (
        DuplicateApplicationNameError,
        InvalidApplicationNameError,
        InvalidStoreUrlError,
    ) as exc:
        return _render_page(
            request=request,
            service=service,
            session=session,
            error=str(exc),
            open_dialog="edit",
            form_values={
                "id": application_id,
                "name": name,
                "android_url": android_url,
                "ios_url": ios_url,
            },
            response_status=status.HTTP_400_BAD_REQUEST,
        )
    except ApplicationPersistenceError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    return RedirectResponse(
        url="/applications?notice=updated",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post(
    "/applications/{application_id}/delete",
    include_in_schema=False,
)
def delete_application(
    application_id: ApplicationId,
    csrf: CsrfProtection,
    session: DatabaseSession,
) -> RedirectResponse:
    del csrf
    try:
        _service(session).delete(application_id)
    except ApplicationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ApplicationPersistenceError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    return RedirectResponse(
        url="/applications?notice=deleted",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get(
    "/applications/{application_id}",
    response_class=HTMLResponse,
    include_in_schema=False,
)
def show_application_details(
    request: Request,
    application_id: ApplicationId,
    session: DatabaseSession,
) -> HTMLResponse:
    try:
        application = _service(session).get(application_id)
        analytics = AnalyticsService(session).get_application(application_id)
    except (ApplicationNotFoundError, ApplicationAnalyticsNotFoundError) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return templates.TemplateResponse(
        request=request,
        name="application_detail.html",
        context={"application": application, "analytics": analytics},
        headers={"Cache-Control": "no-store"},
    )


def _service(session: Session) -> ApplicationManagementService:
    return ApplicationManagementService(
        session=session,
        public_base_url=str(settings.public_base_url),
    )


def _render_page(
    request: Request,
    service: ApplicationManagementService,
    session: Session,
    *,
    search: str = "",
    page: int = 1,
    per_page: int = 25,
    notice: str | None = None,
    error: str | None = None,
    open_dialog: str | None = None,
    form_values: dict[str, str | int] | None = None,
    response_status: int = status.HTTP_200_OK,
) -> HTMLResponse:
    application_page = service.paginate(search, page, per_page)
    application_ids = tuple(item.id for item in application_page.items)
    statistics = AnalyticsService(session).get_statistics_for(application_ids)
    return templates.TemplateResponse(
        request=request,
        name="applications.html",
        context={
            "applications": application_page.items,
            "pagination": application_page,
            "scan_statistics": {item.application_id: item for item in statistics},
            "search": search,
            "notice": notice,
            "error": error,
            "open_dialog": open_dialog,
            "form_values": form_values or {},
        },
        status_code=response_status,
        headers={"Cache-Control": "no-store"},
    )
