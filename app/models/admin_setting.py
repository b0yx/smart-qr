from datetime import datetime

from sqlalchemy import CheckConstraint, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.types import UTCDateTime


class AdminSetting(Base):
    """Singleton record containing persisted internal administration defaults."""

    __tablename__ = "admin_settings"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_admin_settings_singleton"),
        CheckConstraint(
            "default_qr_size IN (256, 320, 512, 1024)",
            name="ck_admin_settings_qr_size",
        ),
        CheckConstraint(
            "qr_error_correction IN ('L', 'M', 'Q', 'H')",
            name="ck_admin_settings_error_correction",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    company_name: Mapped[str] = mapped_column(String(255))
    company_logo_url: Mapped[str | None] = mapped_column(String(2048))
    default_qr_size: Mapped[int] = mapped_column(Integer, default=320)
    qr_error_correction: Mapped[str] = mapped_column(String(1), default="H")
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        server_default=func.now(),
        onupdate=func.now(),
    )
