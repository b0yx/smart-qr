from datetime import UTC, datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.types import UTCDateTime


def _utc_now() -> datetime:
    return datetime.now(UTC)


class ScanLog(Base):
    """A single successful device-aware Smart Link redirect."""

    __tablename__ = "scan_logs"
    __table_args__ = (
        CheckConstraint(
            "device_type IN ('android', 'ios')",
            name="ck_scan_logs_device_type",
        ),
        Index(
            "ix_scan_logs_smart_link_scanned_at",
            "smart_link_id",
            "scanned_at",
        ),
        Index("ix_scan_logs_device_type", "device_type"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    smart_link_id: Mapped[int] = mapped_column(
        ForeignKey("smart_links.id", ondelete="CASCADE"),
        nullable=False,
    )
    device_type: Mapped[str] = mapped_column(String(16), nullable=False)
    user_agent: Mapped[str | None] = mapped_column(Text)
    ip_address: Mapped[str | None] = mapped_column(String(45))
    referer: Mapped[str | None] = mapped_column(Text)
    scanned_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        default=_utc_now,
        server_default=func.now(),
        nullable=False,
    )
