from functools import lru_cache

from pydantic import AnyHttpUrl, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        frozen=True,
    )

    # ------------------------------------------------------------------
    # Application
    # ------------------------------------------------------------------

    app_name: str = Field(default="Smart QR", alias="APP_NAME")
    app_version: str = Field(default="1.2.1", alias="APP_VERSION")
    debug: bool = Field(default=False, alias="APP_DEBUG")
    deployment_environment: str = Field(
        default="development",
        alias="DEPLOYMENT_ENVIRONMENT",
    )

    # ------------------------------------------------------------------
    # Database
    # ------------------------------------------------------------------

    database_url: str = Field(
        default="sqlite:///smartqr.db",
        alias="DATABASE_URL",
    )

    # ------------------------------------------------------------------
    # Public URL
    # ------------------------------------------------------------------

    public_base_url: AnyHttpUrl = Field(
        default="http://127.0.0.1:8000",
        alias="PUBLIC_BASE_URL",
    )

    # ------------------------------------------------------------------
    # Company Brand
    # ------------------------------------------------------------------

    company_name: str = Field(default="Company", alias="COMPANY_NAME")
    company_logo_url: AnyHttpUrl | None = Field(
        default=None,
        alias="COMPANY_LOGO_URL",
    )

    # ------------------------------------------------------------------
    # Administration security
    # ------------------------------------------------------------------

    admin_username: str = Field(default="admin", alias="ADMIN_USERNAME")
    admin_password_hash: str | None = Field(
        default=None,
        alias="ADMIN_PASSWORD_HASH",
    )
    session_secret_key: str = Field(
        default="development-only-session-secret-change-me",
        min_length=32,
        alias="SESSION_SECRET_KEY",
    )
    session_max_age_seconds: int = Field(
        default=28_800,
        ge=300,
        le=604_800,
        alias="SESSION_MAX_AGE_SECONDS",
    )

    @property
    def is_production(self) -> bool:
        return self.deployment_environment.casefold() == "production"

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if not self.is_production:
            return self
        if not self.admin_password_hash:
            raise ValueError("ADMIN_PASSWORD_HASH is required in production")
        if self.session_secret_key.startswith("development-only-"):
            raise ValueError("Set a unique SESSION_SECRET_KEY in production")
        return self


@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached immutable Settings instance.
    """
    return Settings()


settings = get_settings()
