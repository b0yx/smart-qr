from app.routers.landing import router as landing_router
from app.routers.qr import router as qr_router
from app.routers.redirect import router as redirect_router

__all__ = ["landing_router", "qr_router", "redirect_router"]
