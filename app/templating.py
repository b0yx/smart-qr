from datetime import UTC, datetime
from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.config import settings
from app.security import get_csrf_token


def _admin_context(request: Request) -> dict[str, str]:
    """Provide shared, request-aware values to internal admin templates."""
    company_logo_url = (
        str(settings.company_logo_url)
        if settings.company_logo_url
        else "/static/company-logo.svg"
    )
    return {
        "current_path": request.url.path,
        "shell_company_name": settings.company_name,
        "shell_company_logo_url": company_logo_url,
        "csrf_token": get_csrf_token(request),
    }


templates = Jinja2Templates(
    directory=Path(__file__).resolve().parent / "templates",
    context_processors=[_admin_context],
)


def _format_utc_datetime(value: datetime | None) -> str:
    if value is None:
        return "Never"
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


templates.env.filters["utc_datetime"] = _format_utc_datetime
