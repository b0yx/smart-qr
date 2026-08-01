from functools import lru_cache

from pydantic import AnyHttpUrl, Field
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

    app_name: str = Field(default="Smart Link", alias="APP_NAME")
    app_version: str = Field(default="0.1.0", alias="APP_VERSION")
    debug: bool = Field(default=False, alias="APP_DEBUG")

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


@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached immutable Settings instance.
    """
    return Settings()


settings = get_settings()
