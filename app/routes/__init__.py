from app.routes.dashboard import router as dashboard_router
from app.routes.sync import router as sync_router
from app.routes.nutrition import router as nutrition_router
from app.routes.training import router as training_router
from app.routes.profile import router as profile_router
from app.routes.analysis import router as analysis_router

__all__ = ["dashboard_router", "sync_router", "nutrition_router", "training_router", "profile_router", "analysis_router"]