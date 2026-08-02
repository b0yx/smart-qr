from dataclasses import dataclass
from secrets import token_hex
from urllib.parse import quote

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.smart_link import SmartLink
from app.services.store_url_validator import StoreUrlValidator


class InvalidApplicationNameError(ValueError):
    """Raised when an application name is empty or too long."""


class DuplicateApplicationNameError(ValueError):
    """Raised when an application name is already in use."""


class SmartLinkPersistenceError(RuntimeError):
    """Raised when a Smart Link cannot be persisted."""


@dataclass(frozen=True, slots=True)
class CreatedSmartLink:
    """QR image location returned after creating a Smart Link."""

    id: int
    slug: str
    qr_url: str


class SmartLinkCreatorService:
    """Validate store URLs and persist a new automatically named Smart Link."""

    _MAX_SLUG_ATTEMPTS = 3

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(
        self,
        android_url: str,
        ios_url: str,
        *,
        name: str = "Mobile App",
    ) -> CreatedSmartLink:
        validated_name = self.validate_name(name)
        validated_android_url = StoreUrlValidator.validate_android(android_url)
        validated_ios_url = StoreUrlValidator.validate_ios(ios_url)
        if self._name_exists(validated_name):
            raise DuplicateApplicationNameError(
                "An application with this name already exists"
            )

        for _ in range(self._MAX_SLUG_ATTEMPTS):
            slug = token_hex(6)
            smart_link = SmartLink(
                slug=slug,
                name=validated_name,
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
            except IntegrityError as exc:
                self._session.rollback()
                if self._name_exists(validated_name):
                    raise DuplicateApplicationNameError(
                        "An application with this name already exists"
                    ) from exc
                continue
            except SQLAlchemyError as exc:
                self._session.rollback()
                raise SmartLinkPersistenceError(
                    "Unable to create the application"
                ) from exc

            encoded_slug = quote(slug, safe="")
            return CreatedSmartLink(
                id=smart_link.id,
                slug=slug,
                qr_url=f"/links/{encoded_slug}/qr",
            )

        raise RuntimeError("Unable to generate a unique Smart Link slug")

    def _name_exists(self, name: str) -> bool:
        statement = select(SmartLink.id).where(
            func.lower(SmartLink.name) == name.casefold()
        )
        return self._session.scalar(statement) is not None

    @staticmethod
    def validate_name(value: str) -> str:
        normalized_value = " ".join(value.split())
        if not normalized_value or len(normalized_value) > 255:
            raise InvalidApplicationNameError(
                "Application name must contain between 1 and 255 characters"
            )
        return normalized_value
