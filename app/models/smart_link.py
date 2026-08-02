from sqlalchemy import Boolean, Index, String, Text, func, true
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SmartLink(Base):
    """A slug and its mobile application-store destinations."""

    __tablename__ = "smart_links"
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    app_icon_url: Mapped[str | None] = mapped_column(String(2048))
    android_url: Mapped[str] = mapped_column(String(2048))
    ios_url: Mapped[str] = mapped_column(String(2048))
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=true(),
    )

    __table_args__ = (
        Index("uq_smart_links_name_lower", func.lower(name), unique=True),
    )
