from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.smart_link_creator import (
    InvalidStoreUrlError,
    SmartLinkCreatorService,
)

router = APIRouter(tags=["Smart Links"])
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[1] / "templates")

DatabaseSession = Annotated[Session, Depends(get_db)]
StoreUrl = Annotated[str, Form()]


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def show_homepage(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={
            "created_link": None,
            "error": None,
            "android_url": "",
            "ios_url": "",
        },
        headers={"Cache-Control": "no-store"},
    )


@router.post("/", response_class=HTMLResponse, include_in_schema=False)
def create_smart_link(
    request: Request,
    session: DatabaseSession,
    android_url: StoreUrl,
    ios_url: StoreUrl,
) -> HTMLResponse:
    service = SmartLinkCreatorService(session=session)

    try:
        created_link = service.create(android_url, ios_url)
    except InvalidStoreUrlError as exc:
        return templates.TemplateResponse(
            request=request,
            name="home.html",
            context={
                "created_link": None,
                "error": str(exc),
                "android_url": android_url,
                "ios_url": ios_url,
            },
            status_code=status.HTTP_400_BAD_REQUEST,
            headers={"Cache-Control": "no-store"},
        )

    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={
            "created_link": created_link,
            "error": None,
            "android_url": "",
            "ios_url": "",
        },
        status_code=status.HTTP_201_CREATED,
        headers={"Cache-Control": "no-store"},
    )
