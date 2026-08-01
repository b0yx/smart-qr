from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.smart_link import SmartLink
from app.services.device_detector import (
    DeviceDetector,
    DeviceOS,
    UnsupportedDeviceError,
)


class SmartLinkNotFoundError(LookupError):
    """Raised when no Smart Link exists for a requested slug."""


class SmartLinkInactiveError(RuntimeError):
    """Raised when an inactive Smart Link is requested."""


@dataclass(frozen=True, slots=True)
class RedirectResolution:
    """A resolved destination plus the identifiers needed for scan tracking."""

    smart_link_id: int
    device_os: DeviceOS | None
    destination_url: str


class SmartLinkRedirectService:
    """Resolve a Smart Link slug to its device-specific destination."""

    def __init__(self, session: Session, device_detector: DeviceDetector) -> None:
        self._session = session
        self._device_detector = device_detector

    def resolve(self, slug: str, user_agent: str | None) -> str:
        return self.resolve_with_context(slug, user_agent).destination_url

    def resolve_with_context(
        self,
        slug: str,
        user_agent: str | None,
    ) -> RedirectResolution:
        statement = select(SmartLink).where(SmartLink.slug == slug)
        smart_link = self._session.scalar(statement)

        if smart_link is None:
            raise SmartLinkNotFoundError(f"Smart Link '{slug}' was not found")
        if not smart_link.is_active:
            raise SmartLinkInactiveError(f"Smart Link '{slug}' is inactive")

        try:
            device_os = self._device_detector.detect(user_agent)
        except UnsupportedDeviceError:
            return RedirectResolution(
                smart_link_id=smart_link.id,
                device_os=None,
                destination_url=f"/l/{smart_link.slug}",
            )
        if device_os is DeviceOS.ANDROID:
            destination_url = smart_link.android_url
        else:
            destination_url = smart_link.ios_url

        return RedirectResolution(
            smart_link_id=smart_link.id,
            device_os=device_os,
            destination_url=destination_url,
        )
