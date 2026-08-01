from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Path, status
from sqlalchemy.orm import Session
from starlette.responses import RedirectResponse

from app.database import get_db
from app.services.device_detector import DeviceDetector, UnsupportedDeviceError
from app.services.smart_link_redirect import (
    SmartLinkNotFoundError,
    SmartLinkRedirectService,
)

router = APIRouter(tags=["Smart Links"])

DatabaseSession = Annotated[Session, Depends(get_db)]
Slug = Annotated[str, Path(min_length=1, max_length=100)]
UserAgent = Annotated[str | None, Header(alias="User-Agent")]


@router.get(
    "/d/{slug}",
    response_class=RedirectResponse,
    status_code=status.HTTP_302_FOUND,
    responses={
        status.HTTP_400_BAD_REQUEST: {"description": "Unsupported device"},
        status.HTTP_404_NOT_FOUND: {"description": "Smart Link not found"},
    },
)
def redirect_smart_link(
    slug: Slug,
    session: DatabaseSession,
    user_agent: UserAgent = None,
) -> RedirectResponse:
    service = SmartLinkRedirectService(
        session=session,
        device_detector=DeviceDetector(),
    )

    try:
        destination_url = service.resolve(slug, user_agent)
    except SmartLinkNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except UnsupportedDeviceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return RedirectResponse(
        url=destination_url,
        status_code=status.HTTP_302_FOUND,
    )
