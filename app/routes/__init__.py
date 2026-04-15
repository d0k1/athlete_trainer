from app.routes.dashboard import router as dashboard_router
from app.routes.sync import router as sync_router
from app.routes.nutrition import router as nutrition_router

__all__ = ["dashboard_router", "sync_router", "nutrition_router"]