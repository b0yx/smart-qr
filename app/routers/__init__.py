from app.routers.admin import router as admin_router
from app.routers.applications import router as applications_router
from app.routers.auth import router as auth_router
from app.routers.health import router as health_router
from app.routers.landing import router as landing_router
from app.routers.qr import router as qr_router
from app.routers.redirect import router as redirect_router

__all__ = [
    "applications_router",
    "admin_router",
    "auth_router",
    "health_router",
    "landing_router",
    "qr_router",
    "redirect_router",
]
