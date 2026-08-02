from html import escape

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.smart_link import SmartLink
from app.routers.applications import templates
from app.services.application_management import ApplicationManagementService
from app.services.smart_link_creator import DuplicateApplicationNameError
from app.services.store_url_validator import InvalidStoreUrlError

ANDROID_URL = "https://play.google.com/store/apps/details?id=com.example.mobile"
IOS_URL = "https://apps.apple.com/app/id123456789"
UPDATED_ANDROID_URL = (
    "https://play.google.com/store/apps/details?id=com.example.mobile.updated"
)
UPDATED_IOS_URL = "https://apps.apple.com/app/id987654321"
PUBLIC_BASE_URL = "https://links.example.com"


def test_application_crud_preserves_slug(session: Session) -> None:
    service = ApplicationManagementService(session, PUBLIC_BASE_URL)

    service.create("  Company   Mobile  ", ANDROID_URL, IOS_URL)

    application = session.scalar(select(SmartLink))
    assert application is not None
    application_id = application.id
    original_slug = application.slug
    assert application.name == "Company Mobile"

    managed_application = service.list()[0]
    assert managed_application.smart_link_url == (
        f"{PUBLIC_BASE_URL}/d/{original_slug}"
    )
    assert managed_application.qr_url == f"/links/{original_slug}/qr?download=true"

    service.update(
        application_id,
        "Company App",
        UPDATED_ANDROID_URL,
        UPDATED_IOS_URL,
    )

    updated_application = session.get(SmartLink, application_id)
    assert updated_application is not None
    assert updated_application.name == "Company App"
    assert updated_application.slug == original_slug
    assert updated_application.android_url == UPDATED_ANDROID_URL
    assert updated_application.ios_url == UPDATED_IOS_URL

    service.delete(application_id)
    assert session.get(SmartLink, application_id) is None


def test_search_filters_by_application_name(session: Session) -> None:
    session.add_all(
        [
            _application("crm", "CRM Mobile"),
            _application("warehouse", "Warehouse Scanner"),
        ]
    )
    session.commit()

    applications = ApplicationManagementService(session, PUBLIC_BASE_URL).list("crm")

    assert [application.name for application in applications] == ["CRM Mobile"]


def test_invalid_store_url_is_not_persisted(session: Session) -> None:
    service = ApplicationManagementService(session, PUBLIC_BASE_URL)

    with pytest.raises(InvalidStoreUrlError, match="valid HTTPS Google Play"):
        service.create(
            "Invalid Application",
            "https://example.com/not-google-play",
            IOS_URL,
        )

    assert session.scalar(select(func.count()).select_from(SmartLink)) == 0


def test_pagination_and_duplicate_names(session: Session) -> None:
    service = ApplicationManagementService(session, PUBLIC_BASE_URL)
    for index in range(6):
        service.create(f"Application {index}", ANDROID_URL, IOS_URL)

    page = service.paginate(page=2, per_page=2)

    assert page.total == 6
    assert page.total_pages == 3
    assert page.page == 2
    assert len(page.items) == 2
    with pytest.raises(DuplicateApplicationNameError, match="already exists"):
        service.create("application 0", ANDROID_URL, IOS_URL)


def test_management_template_exposes_required_actions(session: Session) -> None:
    service = ApplicationManagementService(session, PUBLIC_BASE_URL)
    service.create("Company Mobile", ANDROID_URL, IOS_URL)
    application = service.list()[0]

    rendered = templates.get_template("applications.html").render(
        applications=[application],
        pagination=service.paginate(),
        search="",
        notice=None,
        error=None,
        open_dialog=None,
        form_values={},
    )

    assert "Create application" in rendered
    assert "Edit application" in rendered
    assert "Delete application?" in rendered
    assert "Download QR" in rendered
    assert "Search applications" in rendered
    assert escape(application.smart_link_url, quote=True) in rendered


def _application(slug: str, name: str) -> SmartLink:
    return SmartLink(
        slug=slug,
        name=name,
        description="Internal application",
        app_icon_url=None,
        android_url=ANDROID_URL,
        ios_url=IOS_URL,
    )
