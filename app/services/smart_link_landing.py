from dataclasses import dataclass
from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.smart_link import SmartLink
from app.services.device_detector import (
    DeviceDetector,
    UnsupportedDeviceError,
)


class SmartLinkLandingNotFoundError(LookupError):
    """Raised when a landing page is requested for an unknown Smart Link."""


class SmartLinkLandingInactiveError(RuntimeError):
    """Raised when a landing page is requested for an inactive Smart Link."""


@dataclass(frozen=True, slots=True)
class LandingPage:
    """Presentation-ready content for a public Smart Link landing page."""

    name: str
    description: str
    company_name: str
    company_logo_url: str
    app_icon_url: str
    android_url: str
    ios_url: str
    canonical_url: str
    title: str
    meta_description: str
    recommended_platform: str | None
    structured_data: dict[str, object]


class SmartLinkLandingService:
    """Build SEO metadata and download choices for a Smart Link landing page."""

    def __init__(
        self,
        session: Session,
        device_detector: DeviceDetector,
        public_base_url: str,
        company_name: str,
        company_logo_url: str | None,
    ) -> None:
        self._session = session
        self._device_detector = device_detector
        self._public_base_url = public_base_url.rstrip("/")
        self._company_name = company_name
        self._company_logo_url = company_logo_url

    def get_page(self, slug: str, user_agent: str | None) -> LandingPage:
        statement = select(SmartLink).where(SmartLink.slug == slug)
        smart_link = self._session.scalar(statement)

        if smart_link is None:
            raise SmartLinkLandingNotFoundError(f"Smart Link '{slug}' was not found")
        if not smart_link.is_active:
            raise SmartLinkLandingInactiveError(f"Smart Link '{slug}' is inactive")

        encoded_slug = quote(smart_link.slug, safe="")
        canonical_url = f"{self._public_base_url}/l/{encoded_slug}"
        company_logo_url = self._company_logo_url or (
            f"{self._public_base_url}/static/company-logo.svg"
        )
        app_icon_url = smart_link.app_icon_url or (
            f"{self._public_base_url}/static/app-icon.svg"
        )
        title = f"Download {smart_link.name} Mobile App | {self._company_name}"
        meta_description = self._build_meta_description(smart_link.description)
        recommended_platform = self._detect_platform(user_agent)

        structured_data: dict[str, object] = {
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            "name": smart_link.name,
            "description": smart_link.description,
            "url": canonical_url,
            "image": app_icon_url,
            "applicationCategory": "MobileApplication",
            "operatingSystem": "Android, iOS",
            "downloadUrl": [smart_link.android_url, smart_link.ios_url],
            "publisher": {
                "@type": "Organization",
                "name": self._company_name,
                "logo": company_logo_url,
            },
        }

        return LandingPage(
            name=smart_link.name,
            description=smart_link.description,
            company_name=self._company_name,
            company_logo_url=company_logo_url,
            app_icon_url=app_icon_url,
            android_url=smart_link.android_url,
            ios_url=smart_link.ios_url,
            canonical_url=canonical_url,
            title=title,
            meta_description=meta_description,
            recommended_platform=recommended_platform,
            structured_data=structured_data,
        )

    @staticmethod
    def _build_meta_description(description: str) -> str:
        normalized_description = " ".join(description.split())
        if len(normalized_description) <= 160:
            return normalized_description

        shortened_description = normalized_description[:157].rsplit(" ", 1)[0]
        return f"{shortened_description or normalized_description[:157]}..."

    def _detect_platform(self, user_agent: str | None) -> str | None:
        try:
            return self._device_detector.detect(user_agent).value
        except UnsupportedDeviceError:
            return None
