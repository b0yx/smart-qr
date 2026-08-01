from dataclasses import dataclass
from secrets import token_hex
from urllib.parse import quote, urlsplit

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.smart_link import SmartLink


class InvalidStoreUrlError(ValueError):
    """Raised when a submitted URL is not from the expected application store."""


@dataclass(frozen=True, slots=True)
class CreatedSmartLink:
    """QR image location returned after creating a Smart Link."""

    qr_url: str


class SmartLinkCreatorService:
    """Validate store URLs and persist a new automatically named Smart Link."""

    _MAX_SLUG_ATTEMPTS = 3

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, android_url: str, ios_url: str) -> CreatedSmartLink:
        validated_android_url = self._validate_store_url(
            android_url,
            expected_host="play.google.com",
            store_name="Google Play",
        )
        validated_ios_url = self._validate_store_url(
            ios_url,
            expected_host="apps.apple.com",
            store_name="Apple App Store",
        )

        for _ in range(self._MAX_SLUG_ATTEMPTS):
            slug = token_hex(6)
            smart_link = SmartLink(
                slug=slug,
                name="Mobile App",
                description=(
                    "Download this mobile application from Google Play "
                    "or the Apple App Store."
                ),
                app_icon_url=None,
                android_url=validated_android_url,
                ios_url=validated_ios_url,
            )
            self._session.add(smart_link)

            try:
                self._session.commit()
            except IntegrityError:
                self._session.rollback()
                continue

            encoded_slug = quote(slug, safe="")
            return CreatedSmartLink(
                qr_url=f"/links/{encoded_slug}/qr",
            )

        raise RuntimeError("Unable to generate a unique Smart Link slug")

    @staticmethod
    def _validate_store_url(
        value: str,
        expected_host: str,
        store_name: str,
    ) -> str:
        normalized_value = value.strip()
        parsed_url = urlsplit(normalized_value)

        if (
            parsed_url.scheme != "https"
            or parsed_url.hostname != expected_host
            or not parsed_url.path
            or len(normalized_value) > 2048
        ):
            raise InvalidStoreUrlError(
                f"Enter a valid HTTPS {store_name} application URL"
            )

        return normalized_value
