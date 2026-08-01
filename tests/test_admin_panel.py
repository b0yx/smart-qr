from importlib.metadata import version

import pytest
from sqlalchemy.orm import Session

from app.models.smart_link import SmartLink
from app.routers.admin import redirect_to_dashboard
from app.services.admin_settings import (
    AdminSettingsService,
    InvalidAdminSettingsError,
)
from app.services.analytics import AnalyticsService
from app.services.dashboard import DashboardService
from app.services.system_information import SystemInformationService
from app.templating import templates

ANDROID_URL = "https://play.google.com/store/apps/details?id=com.example.mobile"
IOS_URL = "https://apps.apple.com/app/id123456789"


def test_dashboard_counts_existing_application_relationships(session: Session) -> None:
    session.add_all(
        [
            _application("first", "First App", is_active=True),
            _application("second", "Second App", is_active=False),
            _application("third", "Third App", is_active=True),
        ]
    )
    session.commit()

    overview = DashboardService(session, "https://links.example.com").get_overview()

    assert overview.total_applications == 3
    assert overview.active_applications == 2
    assert overview.generated_qr_codes == 3
    assert overview.total_smart_links == 3
    assert [item.name for item in overview.recent_applications] == [
        "Third App",
        "Second App",
        "First App",
    ]
    assert overview.latest_generated_links == overview.recent_applications


def test_dashboard_and_navigation_render_professional_empty_states(
    session: Session,
) -> None:
    overview = DashboardService(session, "https://links.example.com").get_overview()
    rendered = templates.get_template("dashboard.html").render(
        overview=overview,
        current_path="/dashboard",
        shell_company_name="Company",
        shell_company_logo_url="/static/company-logo.svg",
        notice=None,
        error=None,
        open_dialog=None,
    )

    assert "Total Applications" in rendered
    assert "No applications yet" in rendered
    assert 'href="/applications"' in rendered
    assert 'href="/analytics"' in rendered
    assert 'href="/settings"' in rendered
    assert 'href="/about"' in rendered
    assert 'aria-current="page"' in rendered


def test_settings_persist(session: Session) -> None:
    service = AdminSettingsService(session)

    values = service.update(
        company_name="  Example   Company ",
        company_logo_url="https://example.com/logo.png",
        qr_size=512,
        error_correction="h",
    )

    assert values.company_name == "Example Company"
    assert values.company_logo_url == "https://example.com/logo.png"
    assert values.qr_size == 512
    assert values.error_correction == "H"
    assert service.get("Fallback", None) == values

    with pytest.raises(InvalidAdminSettingsError, match="supported default QR size"):
        service.validate("Company", "", 999, "H")


def test_about_information_reports_runtime_versions() -> None:
    information = SystemInformationService().get("1.2.1", "test")

    assert information.application_version == "1.2.1"
    assert information.fastapi_version == version("fastapi")
    assert information.sqlalchemy_version == version("sqlalchemy")
    assert information.python_version
    assert information.deployment_environment == "test"


def test_admin_support_pages_render_expected_content(session: Session) -> None:
    settings_service = AdminSettingsService(session)
    values = settings_service.get("Company", None)
    information = SystemInformationService().get("1.2.1", "test")
    shared_context = {
        "shell_company_name": "Company",
        "shell_company_logo_url": "/static/company-logo.svg",
        "notice": None,
        "error": None,
        "open_dialog": None,
    }

    settings_page = templates.get_template("settings.html").render(
        **shared_context,
        current_path="/settings",
        values=values,
        qr_sizes=settings_service.QR_SIZES,
        error_correction_levels=settings_service.ERROR_CORRECTION_LEVELS,
    )
    analytics_page = templates.get_template("analytics.html").render(
        **shared_context,
        current_path="/analytics",
        overview=AnalyticsService(session).get_overview(),
    )
    about_page = templates.get_template("about.html").render(
        **shared_context,
        current_path="/about",
        information=information,
    )

    assert "Company Logo" in settings_page
    assert "Default QR Size" in settings_page
    assert "stored in the application database" in settings_page
    assert "Total Scans" in analytics_page
    assert "No scan data yet" in analytics_page
    assert "Python Version" in about_page
    assert "Deployment Environment" in about_page


def test_root_redirects_to_dashboard() -> None:
    response = redirect_to_dashboard()

    assert response.status_code == 302
    assert response.headers["location"] == "/dashboard"


def _application(slug: str, name: str, *, is_active: bool) -> SmartLink:
    return SmartLink(
        slug=slug,
        name=name,
        description="Internal application",
        app_icon_url=None,
        android_url=ANDROID_URL,
        ios_url=IOS_URL,
        is_active=is_active,
    )
