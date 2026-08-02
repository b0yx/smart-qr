from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.smart_link import SmartLink
from app.services.application_management import (
    ApplicationManagementService,
    ManagedApplication,
)


@dataclass(frozen=True, slots=True)
class DashboardOverview:
    """Read-only summary of the current Smart QR application inventory."""

    total_applications: int
    active_applications: int
    generated_qr_codes: int
    total_smart_links: int
    recent_applications: tuple[ManagedApplication, ...]
    latest_generated_links: tuple[ManagedApplication, ...]


class DashboardService:
    """Build dashboard metrics exclusively from existing Smart Link records."""

    _RECENT_LIMIT = 5

    def __init__(self, session: Session, public_base_url: str) -> None:
        self._session = session
        self._application_service = ApplicationManagementService(
            session=session,
            public_base_url=public_base_url,
        )

    def get_overview(self) -> DashboardOverview:
        total_applications = self._count()
        active_applications = self._count(active_only=True)
        recent_applications = tuple(
            self._application_service.list_recent(self._RECENT_LIMIT)
        )

        # Each application owns one Smart Link and one dynamically generated QR.
        return DashboardOverview(
            total_applications=total_applications,
            active_applications=active_applications,
            generated_qr_codes=total_applications,
            total_smart_links=total_applications,
            recent_applications=recent_applications,
            latest_generated_links=recent_applications,
        )

    def _count(self, *, active_only: bool = False) -> int:
        statement = select(func.count(SmartLink.id))
        if active_only:
            statement = statement.where(SmartLink.is_active.is_(True))
        return self._session.scalar(statement) or 0
