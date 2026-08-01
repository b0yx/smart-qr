from __future__ import annotations

from dataclasses import dataclass
from math import ceil
from urllib.parse import quote

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.smart_link import SmartLink
from app.services.smart_link_creator import (
    DuplicateApplicationNameError,
    SmartLinkCreatorService,
    SmartLinkPersistenceError,
)
from app.services.store_url_validator import StoreUrlValidator


class ApplicationNotFoundError(LookupError):
    """Raised when a managed application does not exist."""


class ApplicationPersistenceError(RuntimeError):
    """Raised when an application mutation cannot be committed."""


@dataclass(frozen=True, slots=True)
class ManagedApplication:
    """Presentation-ready application data for the internal management page."""

    id: int
    name: str
    android_url: str
    ios_url: str
    smart_link_url: str
    qr_url: str
    is_active: bool


@dataclass(frozen=True, slots=True)
class ApplicationPage:
    items: tuple[ManagedApplication, ...]
    page: int
    per_page: int
    total: int
    total_pages: int


class ApplicationManagementService:
    """List and maintain applications without changing their Smart Link slugs."""

    def __init__(self, session: Session, public_base_url: str) -> None:
        self._session = session
        self._public_base_url = public_base_url.rstrip("/")

    def list(self, search: str = "") -> list[ManagedApplication]:
        return list(self.paginate(search=search, page=1, per_page=50).items)

    def paginate(
        self,
        search: str = "",
        page: int = 1,
        per_page: int = 25,
    ) -> ApplicationPage:
        page = max(1, page)
        per_page = min(max(1, per_page), 100)
        normalized_search = search.strip()
        statement = select(SmartLink)
        count_statement = select(func.count()).select_from(SmartLink)

        if normalized_search:
            escaped_search = (
                normalized_search.replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            statement = statement.where(
                SmartLink.name.ilike(f"%{escaped_search}%", escape="\\")
            )
            count_statement = count_statement.where(
                SmartLink.name.ilike(f"%{escaped_search}%", escape="\\")
            )

        total = int(self._session.scalar(count_statement) or 0)
        total_pages = max(1, ceil(total / per_page))
        page = min(page, total_pages)
        statement = (
            statement.order_by(SmartLink.name.asc(), SmartLink.id.asc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )
        return ApplicationPage(
            items=tuple(
                self._to_managed(item) for item in self._session.scalars(statement)
            ),
            page=page,
            per_page=per_page,
            total=total,
            total_pages=total_pages,
        )

    def list_recent(self, limit: int = 5) -> list[ManagedApplication]:
        if limit < 1:
            return []
        statement = select(SmartLink).order_by(SmartLink.id.desc()).limit(limit)
        return [self._to_managed(item) for item in self._session.scalars(statement)]

    def get(self, application_id: int) -> ManagedApplication:
        return self._to_managed(self._get(application_id))

    def create(self, name: str, android_url: str, ios_url: str) -> None:
        try:
            SmartLinkCreatorService(self._session).create(
                android_url,
                ios_url,
                name=name,
            )
        except SmartLinkPersistenceError as exc:
            raise ApplicationPersistenceError(str(exc)) from exc

    def update(
        self,
        application_id: int,
        name: str,
        android_url: str,
        ios_url: str,
    ) -> None:
        validated_name = SmartLinkCreatorService.validate_name(name)
        validated_android_url = StoreUrlValidator.validate_android(android_url)
        validated_ios_url = StoreUrlValidator.validate_ios(ios_url)
        smart_link = self._get(application_id)
        duplicate_statement = select(SmartLink.id).where(
            func.lower(SmartLink.name) == validated_name.casefold(),
            SmartLink.id != application_id,
        )
        if self._session.scalar(duplicate_statement) is not None:
            raise DuplicateApplicationNameError(
                "An application with this name already exists"
            )
        smart_link.name = validated_name
        smart_link.android_url = validated_android_url
        smart_link.ios_url = validated_ios_url
        try:
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise DuplicateApplicationNameError(
                "An application with this name already exists"
            ) from exc
        except SQLAlchemyError as exc:
            self._session.rollback()
            raise ApplicationPersistenceError(
                "Unable to update the application"
            ) from exc

    def delete(self, application_id: int) -> None:
        smart_link = self._get(application_id)
        self._session.delete(smart_link)
        try:
            self._session.commit()
        except SQLAlchemyError as exc:
            self._session.rollback()
            raise ApplicationPersistenceError(
                "Unable to delete the application"
            ) from exc

    def _get(self, application_id: int) -> SmartLink:
        smart_link = self._session.get(SmartLink, application_id)
        if smart_link is None:
            raise ApplicationNotFoundError(
                f"Application with ID {application_id} was not found"
            )
        return smart_link

    def _to_managed(self, smart_link: SmartLink) -> ManagedApplication:
        encoded_slug = quote(smart_link.slug, safe="")
        return ManagedApplication(
            id=smart_link.id,
            name=smart_link.name,
            android_url=smart_link.android_url,
            ios_url=smart_link.ios_url,
            smart_link_url=f"{self._public_base_url}/d/{encoded_slug}",
            qr_url=f"/links/{encoded_slug}/qr?download=true",
            is_active=smart_link.is_active,
        )
