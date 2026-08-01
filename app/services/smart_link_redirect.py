from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.smart_link import SmartLink
from app.services.device_detector import DeviceDetector, DeviceOS


class SmartLinkNotFoundError(LookupError):
    """Raised when no Smart Link exists for a requested slug."""


class SmartLinkRedirectService:
    """Resolve a Smart Link slug to its device-specific destination."""

    def __init__(self, session: Session, device_detector: DeviceDetector) -> None:
        self._session = session
        self._device_detector = device_detector

    def resolve(self, slug: str, user_agent: str | None) -> str:
        statement = select(SmartLink).where(SmartLink.slug == slug)
        smart_link = self._session.scalar(statement)

        if smart_link is None:
            raise SmartLinkNotFoundError(f"Smart Link '{slug}' was not found")

        device_os = self._device_detector.detect(user_agent)
        if device_os is DeviceOS.ANDROID:
            return smart_link.android_url
        return smart_link.ios_url
