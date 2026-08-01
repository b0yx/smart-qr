from dataclasses import dataclass, replace
from datetime import datetime

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.scan_log import ScanLog
from app.models.smart_link import SmartLink


class ApplicationAnalyticsNotFoundError(LookupError):
    """Raised when analytics are requested for an unknown application."""


@dataclass(frozen=True, slots=True)
class ApplicationScanStatistics:
    """Aggregated scan totals for one managed application."""

    application_id: int
    application_name: str
    total_scans: int
    android_scans: int
    ios_scans: int
    last_scan_at: datetime | None
    bar_percentage: float = 0


@dataclass(frozen=True, slots=True)
class RecentScan:
    """A presentation-safe subset of one recent scan record."""

    scanned_at: datetime
    device_type: str
    ip_address: str | None


@dataclass(frozen=True, slots=True)
class AnalyticsOverview:
    """Global analytics cards, application table, and chart inputs."""

    total_scans: int
    android_scans: int
    ios_scans: int
    total_applications: int
    android_percentage: float
    ios_percentage: float
    applications: tuple[ApplicationScanStatistics, ...]
    chart_applications: tuple[ApplicationScanStatistics, ...]


@dataclass(frozen=True, slots=True)
class ApplicationAnalyticsDetail:
    """Aggregates and latest scans for one application detail page."""

    statistics: ApplicationScanStatistics
    recent_scans: tuple[RecentScan, ...]


class AnalyticsService:
    """Execute aggregate scan queries without per-application database access."""

    _RECENT_SCAN_LIMIT = 20
    _CHART_APPLICATION_LIMIT = 10

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_overview(self) -> AnalyticsOverview:
        applications = self._get_application_statistics()
        total_scans = sum(item.total_scans for item in applications)
        android_scans = sum(item.android_scans for item in applications)
        ios_scans = sum(item.ios_scans for item in applications)
        supported_scans = android_scans + ios_scans

        if supported_scans:
            android_percentage = round(android_scans / supported_scans * 100, 1)
            ios_percentage = round(ios_scans / supported_scans * 100, 1)
        else:
            android_percentage = 0
            ios_percentage = 0

        return AnalyticsOverview(
            total_scans=total_scans,
            android_scans=android_scans,
            ios_scans=ios_scans,
            total_applications=len(applications),
            android_percentage=android_percentage,
            ios_percentage=ios_percentage,
            applications=applications,
            chart_applications=applications[: self._CHART_APPLICATION_LIMIT],
        )

    def get_application(self, application_id: int) -> ApplicationAnalyticsDetail:
        statistics = self._get_application_statistics(application_id)
        if not statistics:
            raise ApplicationAnalyticsNotFoundError(
                f"Application with ID {application_id} was not found"
            )

        recent_statement = (
            select(
                ScanLog.scanned_at,
                ScanLog.device_type,
                ScanLog.ip_address,
            )
            .where(ScanLog.smart_link_id == application_id)
            .order_by(ScanLog.scanned_at.desc(), ScanLog.id.desc())
            .limit(self._RECENT_SCAN_LIMIT)
        )
        recent_scans = tuple(
            RecentScan(
                scanned_at=row.scanned_at,
                device_type=row.device_type,
                ip_address=row.ip_address,
            )
            for row in self._session.execute(recent_statement)
        )
        return ApplicationAnalyticsDetail(
            statistics=statistics[0],
            recent_scans=recent_scans,
        )

    def get_statistics_for(
        self,
        application_ids: tuple[int, ...],
    ) -> tuple[ApplicationScanStatistics, ...]:
        if not application_ids:
            return ()
        return self._get_application_statistics(application_ids=application_ids)

    def _get_application_statistics(
        self,
        application_id: int | None = None,
        application_ids: tuple[int, ...] | None = None,
    ) -> tuple[ApplicationScanStatistics, ...]:
        android_count = func.coalesce(
            func.sum(case((ScanLog.device_type == "android", 1), else_=0)),
            0,
        )
        ios_count = func.coalesce(
            func.sum(case((ScanLog.device_type == "ios", 1), else_=0)),
            0,
        )
        statement = (
            select(
                SmartLink.id,
                SmartLink.name,
                func.count(ScanLog.id),
                android_count,
                ios_count,
                func.max(ScanLog.scanned_at),
            )
            .outerjoin(ScanLog, ScanLog.smart_link_id == SmartLink.id)
            .group_by(SmartLink.id, SmartLink.name)
            .order_by(func.count(ScanLog.id).desc(), SmartLink.name.asc())
        )
        if application_id is not None:
            statement = statement.where(SmartLink.id == application_id)
        if application_ids is not None:
            statement = statement.where(SmartLink.id.in_(application_ids))

        statistics = tuple(
            ApplicationScanStatistics(
                application_id=row.id,
                application_name=row.name,
                total_scans=int(row[2]),
                android_scans=int(row[3]),
                ios_scans=int(row[4]),
                last_scan_at=row[5],
            )
            for row in self._session.execute(statement)
        )
        maximum_scans = max((item.total_scans for item in statistics), default=0)
        if not maximum_scans:
            return statistics

        return tuple(
            replace(
                item,
                bar_percentage=round(item.total_scans / maximum_scans * 100, 2),
            )
            for item in statistics
        )
