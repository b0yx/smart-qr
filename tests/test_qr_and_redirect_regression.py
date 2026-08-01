from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.requests import Request

from app.models.scan_log import ScanLog
from app.models.smart_link import SmartLink
from app.routers.qr import generate_smart_link_qr
from app.routers.redirect import redirect_smart_link

ANDROID_URL = "https://play.google.com/store/apps/details?id=com.example.mobile"
IOS_URL = "https://apps.apple.com/app/id123456789"


def test_qr_download_is_png_attachment(session: Session) -> None:
    _insert_application(session)

    response = generate_smart_link_qr("company-app", session, download=True)

    assert response.status_code == 200
    assert response.media_type == "image/png"
    assert response.headers["content-disposition"] == (
        'attachment; filename="smart-link.png"'
    )
    assert bytes(response.body).startswith(b"\x89PNG\r\n\x1a\n")


def test_existing_device_redirect_behavior_is_unchanged(session: Session) -> None:
    _insert_application(session)

    android_response = redirect_smart_link(
        request=_request("Mozilla/5.0 (Linux; Android 14; Mobile)"),
        slug="company-app",
        session=session,
        user_agent="Mozilla/5.0 (Linux; Android 14; Mobile)",
    )
    ios_response = redirect_smart_link(
        request=_request("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5)"),
        slug="company-app",
        session=session,
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_5)",
    )

    assert android_response.status_code == 302
    assert android_response.headers["location"] == ANDROID_URL
    assert ios_response.status_code == 302
    assert ios_response.headers["location"] == IOS_URL
    assert len(list(session.scalars(select(ScanLog)))) == 2


def _insert_application(session: Session) -> None:
    session.add(
        SmartLink(
            slug="company-app",
            name="Company App",
            description="Internal application",
            app_icon_url=None,
            android_url=ANDROID_URL,
            ios_url=IOS_URL,
        )
    )
    session.commit()


def _request(user_agent: str) -> Request:
    return Request(
        {
            "type": "http",
            "method": "GET",
            "scheme": "https",
            "server": ("testserver", 443),
            "path": "/d/company-app",
            "raw_path": b"/d/company-app",
            "query_string": b"",
            "headers": [(b"user-agent", user_agent.encode())],
            "client": ("203.0.113.10", 54321),
        }
    )
