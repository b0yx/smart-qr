from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from fastapi import Path as PathParam
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.services.device_detector import DeviceDetector
from app.services.smart_link_landing import (
    SmartLinkLandingInactiveError,
    SmartLinkLandingNotFoundError,
    SmartLinkLandingService,
)

router = APIRouter(tags=["Smart Links"])
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[1] / "templates")

DatabaseSession = Annotated[Session, Depends(get_db)]
Slug = Annotated[str, PathParam(min_length=1, max_length=100)]
UserAgent = Annotated[str | None, Header(alias="User-Agent")]


@router.get(
    "/l/{slug}",
    response_class=HTMLResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "Smart Link not found"},
        status.HTTP_410_GONE: {"description": "Smart Link is inactive"},
    },
)
def show_smart_link_landing(
    request: Request,
    slug: Slug,
    session: DatabaseSession,
    user_agent: UserAgent = None,
) -> HTMLResponse:
    service = SmartLinkLandingService(
        session=session,
        device_detector=DeviceDetector(),
        public_base_url=str(settings.public_base_url),
        company_name=settings.company_name,
        company_logo_url=(
            str(settings.company_logo_url) if settings.company_logo_url else None
        ),
    )

    try:
        page = service.get_page(slug, user_agent)
    except SmartLinkLandingNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except SmartLinkLandingInactiveError as exc:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail=str(exc),
        ) from exc

    return templates.TemplateResponse(
        request=request,
        name="landing.html",
        context={"page": page},
        headers={
            "Cache-Control": "public, max-age=300, stale-while-revalidate=60",
            "Vary": "User-Agent",
        },
    )
