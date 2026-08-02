from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db

router = APIRouter(tags=["Operations"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.get("/health", response_model=None)
def health(session: DatabaseSession) -> JSONResponse:
    """Report readiness only when the configured database is reachable."""
    try:
        session.execute(select(1))
    except SQLAlchemyError:
        return JSONResponse(
            {"status": "unhealthy"},
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return JSONResponse({"status": "healthy"})
