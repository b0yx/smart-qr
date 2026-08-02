from dataclasses import dataclass
from urllib.parse import urlsplit

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.admin_setting import AdminSetting


class InvalidAdminSettingsError(ValueError):
    """Raised when a persisted administrator setting is invalid."""


@dataclass(frozen=True, slots=True)
class AdminSettingsPreview:
    """Validated persisted administration settings."""

    company_name: str
    company_logo_url: str
    qr_size: int
    error_correction: str


class AdminSettingsPersistenceError(RuntimeError):
    """Raised when administration settings cannot be persisted."""


class AdminSettingsService:
    """Validate and persist the singleton administration settings record."""

    QR_SIZES = (256, 320, 512, 1024)
    ERROR_CORRECTION_LEVELS = ("L", "M", "Q", "H")

    def __init__(self, session: Session) -> None:
        self._session = session

    def get(
        self,
        company_name: str,
        company_logo_url: str | None,
    ) -> AdminSettingsPreview:
        setting = self._session.get(AdminSetting, 1)
        if setting is None:
            return AdminSettingsPreview(
                company_name=company_name,
                company_logo_url=company_logo_url or "",
                qr_size=320,
                error_correction="H",
            )
        return self._to_values(setting)

    def update(
        self,
        company_name: str,
        company_logo_url: str,
        qr_size: int,
        error_correction: str,
    ) -> AdminSettingsPreview:
        values = self.validate(
            company_name,
            company_logo_url,
            qr_size,
            error_correction,
        )
        setting = self._session.get(AdminSetting, 1)
        if setting is None:
            setting = AdminSetting(id=1)
            self._session.add(setting)
        setting.company_name = values.company_name
        setting.company_logo_url = values.company_logo_url or None
        setting.default_qr_size = values.qr_size
        setting.qr_error_correction = values.error_correction
        try:
            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            raise AdminSettingsPersistenceError(
                "Unable to save administrator settings"
            ) from exc
        return values

    def validate(
        self,
        company_name: str,
        company_logo_url: str,
        qr_size: int,
        error_correction: str,
    ) -> AdminSettingsPreview:
        normalized_name = " ".join(company_name.split())
        if not normalized_name or len(normalized_name) > 255:
            raise InvalidAdminSettingsError(
                "Company name must contain between 1 and 255 characters"
            )

        normalized_logo_url = company_logo_url.strip()
        if normalized_logo_url:
            parsed_logo_url = urlsplit(normalized_logo_url)
            if (
                parsed_logo_url.scheme != "https"
                or not parsed_logo_url.hostname
                or len(normalized_logo_url) > 2048
            ):
                raise InvalidAdminSettingsError(
                    "Company logo must be a valid HTTPS URL"
                )

        if qr_size not in self.QR_SIZES:
            raise InvalidAdminSettingsError("Select a supported default QR size")

        normalized_error_correction = error_correction.upper()
        if normalized_error_correction not in self.ERROR_CORRECTION_LEVELS:
            raise InvalidAdminSettingsError(
                "Select a supported QR error correction level"
            )

        return AdminSettingsPreview(
            company_name=normalized_name,
            company_logo_url=normalized_logo_url,
            qr_size=qr_size,
            error_correction=normalized_error_correction,
        )

    @staticmethod
    def _to_values(setting: AdminSetting) -> AdminSettingsPreview:
        return AdminSettingsPreview(
            company_name=setting.company_name,
            company_logo_url=setting.company_logo_url or "",
            qr_size=setting.default_qr_size,
            error_correction=setting.qr_error_correction,
        )
