import logging

from sqlalchemy.orm import Session

from app.models.scan_log import ScanLog
from app.services.device_detector import DeviceOS

logger = logging.getLogger(__name__)


class ScanTrackingService:
    """Persist a redirect scan while containing all analytics failures."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def record(
        self,
        smart_link_id: int,
        device_os: DeviceOS,
        user_agent: str | None,
        ip_address: str | None,
        referer: str | None,
    ) -> bool:
        scan = ScanLog(
            smart_link_id=smart_link_id,
            device_type=device_os.value,
            user_agent=user_agent,
            ip_address=ip_address,
            referer=referer,
        )
        try:
            self._session.add(scan)
            self._session.commit()
        except Exception:
            self._rollback_safely()
            logger.exception(
                "Unable to record Smart Link scan",
                extra={"smart_link_id": smart_link_id},
            )
            return False
        return True

    def _rollback_safely(self) -> None:
        try:
            self._session.rollback()
        except Exception:
            logger.exception("Unable to roll back failed scan analytics transaction")
