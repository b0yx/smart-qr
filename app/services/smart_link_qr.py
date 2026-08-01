from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.smart_link import SmartLink
from app.services.qr_generator import QrGenerator


class SmartLinkQrNotFoundError(LookupError):
    """Raised when QR generation is requested for an unknown Smart Link."""


class SmartLinkInactiveError(RuntimeError):
    """Raised when QR generation is requested for an inactive Smart Link."""


class SmartLinkQrService:
    """Generate a QR containing the public redirect URL for a Smart Link."""

    def __init__(
        self,
        session: Session,
        qr_generator: QrGenerator,
        public_base_url: str,
    ) -> None:
        self._session = session
        self._qr_generator = qr_generator
        self._public_base_url = public_base_url.rstrip("/")

    def generate(self, slug: str) -> bytes:
        statement = select(SmartLink).where(SmartLink.slug == slug)
        smart_link = self._session.scalar(statement)

        if smart_link is None:
            raise SmartLinkQrNotFoundError(f"Smart Link '{slug}' was not found")
        if not smart_link.is_active:
            raise SmartLinkInactiveError(f"Smart Link '{slug}' is inactive")

        encoded_slug = quote(smart_link.slug, safe="")
        smart_link_url = f"{self._public_base_url}/d/{encoded_slug}"
        return self._qr_generator.generate_png(smart_link_url)
