from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.requests import Request

from app.models.scan_log import ScanLog
from app.models.smart_link import SmartLink
from app.routers.redirect import redirect_smart_link
from app.services.analytics import AnalyticsService
from app.services.device_detector import DeviceOS
from app.services.scan_tracking import ScanTrackingService
from app.templating import templates

ANDROID_URL = "https://play.google.com/store/apps/details?id=com.example.mobile"
IOS_URL = "https://apps.apple.com/app/id123456789"


def test_successful_scan_records_required_request_data(session: Session) -> None:
    application = _add_application(session, "mobile", "Mobile App")

    recorded = ScanTrackingService(session).record(
        smart_link_id=application.id,
        device_os=DeviceOS.ANDROID,
        user_agent="Android test agent",
        ip_address="203.0.113.20",
        referer="https://intranet.example.com/apps",
    )

    scan = session.scalar(select(ScanLog))
    assert recorded is True
    assert scan is not None
    assert scan.smart_link_id == application.id
    assert scan.device_type == "android"
    assert scan.user_agent == "Android test agent"
    assert scan.ip_address == "203.0.113.20"
    assert scan.referer == "https://intranet.example.com/apps"
    assert scan.scanned_at.tzinfo is not None


def test_analytics_aggregation_is_accurate_and_sorted(session: Session) -> None:
    first = _add_application(session, "first", "First App")
    second = _add_application(session, "second", "Second App")
    _add_scans(session, first.id, android=3, ios=2)
    _add_scans(session, second.id, android=0, ios=1)

    overview = AnalyticsService(session).get_overview()

    assert overview.total_scans == 6
    assert overview.android_scans == 3
    assert overview.ios_scans == 3
    assert overview.total_applications == 2
    assert overview.android_percentage == 50
    assert overview.ios_percentage == 50
    assert [item.application_name for item in overview.applications] == [
        "First App",
        "Second App",
    ]
    assert overview.applications[0].total_scans == 5
    assert overview.applications[0].android_scans == 3
    assert overview.applications[0].ios_scans == 2
    assert overview.applications[0].bar_percentage == 100
    assert overview.applications[1].bar_percentage == 20


def test_application_analytics_returns_latest_twenty_scans(session: Session) -> None:
    application = _add_application(session, "detail", "Detail App")
    first_scan_at = datetime(2026, 8, 1, tzinfo=UTC)
    session.add_all(
        [
            ScanLog(
                smart_link_id=application.id,
                device_type="android" if index % 2 == 0 else "ios",
                user_agent=None,
                ip_address=f"203.0.113.{index}",
                referer=None,
                scanned_at=first_scan_at + timedelta(minutes=index),
            )
            for index in range(25)
        ]
    )
    session.commit()

    detail = AnalyticsService(session).get_application(application.id)

    assert detail.statistics.total_scans == 25
    assert detail.statistics.android_scans == 13
    assert detail.statistics.ios_scans == 12
    assert len(detail.recent_scans) == 20
    assert detail.recent_scans[0].ip_address == "203.0.113.24"
    assert detail.recent_scans[-1].ip_address == "203.0.113.5"

    rendered = templates.get_template("application_detail.html").render(
        application={
            "id": application.id,
            "name": application.name,
            "is_active": True,
            "smart_link_url": "https://links.example.com/d/detail",
            "qr_url": "/links/detail/qr?download=true",
        },
        analytics=detail,
        current_path=f"/applications/{application.id}",
        shell_company_name="Company",
        shell_company_logo_url="/static/company-logo.svg",
        notice=None,
        error=None,
        open_dialog=None,
    )
    assert "Recent Scans" in rendered
    assert "203.0.113.24" in rendered
    assert "Latest 20" in rendered


def test_redirect_continues_when_tracking_raises(
    session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _add_application(session, "resilient", "Resilient App")

    def fail_tracking(*args: object, **kwargs: object) -> bool:
        raise RuntimeError("analytics unavailable")

    monkeypatch.setattr(ScanTrackingService, "record", fail_tracking)
    response = redirect_smart_link(
        request=_request("/d/resilient"),
        slug="resilient",
        session=session,
        user_agent="Mozilla/5.0 (Linux; Android 14; Mobile)",
        referer=None,
    )

    assert response.status_code == 302
    assert response.headers["location"] == ANDROID_URL


def _add_application(session: Session, slug: str, name: str) -> SmartLink:
    application = SmartLink(
        slug=slug,
        name=name,
        description="Internal application",
        app_icon_url=None,
        android_url=ANDROID_URL,
        ios_url=IOS_URL,
    )
    session.add(application)
    session.commit()
    return application


def _add_scans(
    session: Session,
    application_id: int,
    *,
    android: int,
    ios: int,
) -> None:
    session.add_all(
        [
            ScanLog(smart_link_id=application_id, device_type="android")
            for _ in range(android)
        ]
        + [ScanLog(smart_link_id=application_id, device_type="ios") for _ in range(ios)]
    )
    session.commit()


def _request(path: str) -> Request:
    return Request(
        {
            "type": "http",
            "method": "GET",
            "scheme": "https",
            "server": ("testserver", 443),
            "path": path,
            "raw_path": path.encode(),
            "query_string": b"",
            "headers": [],
            "client": ("203.0.113.30", 12345),
        }
    )
