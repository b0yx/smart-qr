from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.services.qr_generator import QrGenerator
from app.services.smart_link_qr import (
    SmartLinkInactiveError,
    SmartLinkQrNotFoundError,
    SmartLinkQrService,
)

router = APIRouter(tags=["Smart Links"])

DatabaseSession = Annotated[Session, Depends(get_db)]
Slug = Annotated[str, Path(min_length=1, max_length=100)]


@router.get(
    "/links/{slug}/qr",
    response_class=Response,
    responses={
        status.HTTP_200_OK: {
            "description": "QR code PNG",
            "content": {"image/png": {}},
        },
        status.HTTP_404_NOT_FOUND: {"description": "Smart Link not found"},
        status.HTTP_410_GONE: {"description": "Smart Link is inactive"},
    },
)
def generate_smart_link_qr(slug: Slug, session: DatabaseSession) -> Response:
    service = SmartLinkQrService(
        session=session,
        qr_generator=QrGenerator(),
        public_base_url=str(settings.public_base_url),
    )

    try:
        png = service.generate(slug)
    except SmartLinkQrNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except SmartLinkInactiveError as exc:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail=str(exc),
        ) from exc

    return Response(
        content=png,
        media_type="image/png",
        headers={"Cache-Control": "no-store"},
    )
