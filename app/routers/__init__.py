from app.routers.home import router as home_router
from app.routers.landing import router as landing_router
from app.routers.qr import router as qr_router
from app.routers.redirect import router as redirect_router

__all__ = ["home_router", "landing_router", "qr_router", "redirect_router"]
