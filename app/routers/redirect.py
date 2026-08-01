import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Path, Request, status
from sqlalchemy.orm import Session
from starlette.responses import RedirectResponse

from app.database import get_db
from app.services.device_detector import DeviceDetector
from app.services.scan_tracking import ScanTrackingService
from app.services.smart_link_redirect import (
    SmartLinkInactiveError,
    SmartLinkNotFoundError,
    SmartLinkRedirectService,
)

router = APIRouter(tags=["Smart Links"])
logger = logging.getLogger(__name__)

DatabaseSession = Annotated[Session, Depends(get_db)]
Slug = Annotated[str, Path(min_length=1, max_length=100)]
UserAgent = Annotated[str | None, Header(alias="User-Agent")]
Referer = Annotated[str | None, Header(alias="Referer")]


@router.get(
    "/d/{slug}",
    response_class=RedirectResponse,
    status_code=status.HTTP_302_FOUND,
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "Smart Link not found"},
        status.HTTP_410_GONE: {"description": "Smart Link is inactive"},
    },
)
def redirect_smart_link(
    request: Request,
    slug: Slug,
    session: DatabaseSession,
    user_agent: UserAgent = None,
    referer: Referer = None,
) -> RedirectResponse:
    service = SmartLinkRedirectService(
        session=session,
        device_detector=DeviceDetector(),
    )

    try:
        resolution = service.resolve_with_context(slug, user_agent)
    except SmartLinkNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except SmartLinkInactiveError as exc:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail=str(exc),
        ) from exc

    if resolution.device_os is not None:
        try:
            ScanTrackingService(session).record(
                smart_link_id=resolution.smart_link_id,
                device_os=resolution.device_os,
                user_agent=user_agent,
                ip_address=request.client.host if request.client else None,
                referer=referer,
            )
        except Exception:
            logger.exception(
                "Unexpected Smart Link analytics failure",
                extra={"smart_link_id": resolution.smart_link_id},
            )

    return RedirectResponse(
        url=resolution.destination_url,
        status_code=status.HTTP_302_FOUND,
    )
