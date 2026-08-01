from hashlib import sha256
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Path,
    Query,
    Response,
    status,
)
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
Download = Annotated[bool, Query()]
IfNoneMatch = Annotated[str | None, Header(alias="If-None-Match")]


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
def generate_smart_link_qr(
    slug: Slug,
    session: DatabaseSession,
    download: Download = False,
    if_none_match: IfNoneMatch = None,
) -> Response:
    service = SmartLinkQrService(
        session=session,
        qr_generator=QrGenerator(),
        public_base_url=str(settings.public_base_url),
    )

    try:
        content = service.resolve_content(slug)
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

    etag = f'"{sha256(content.encode("utf-8")).hexdigest()}"'
    headers = {
        "Cache-Control": "public, max-age=0, must-revalidate",
        "ETag": etag,
    }
    if download:
        headers["Content-Disposition"] = 'attachment; filename="smart-link.png"'

    if if_none_match and (
        "*" in if_none_match
        or etag in {candidate.strip() for candidate in if_none_match.split(",")}
    ):
        return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers=headers)

    png = service.generate_content(content)

    return Response(
        content=png,
        media_type="image/png",
        headers=headers,
    )
