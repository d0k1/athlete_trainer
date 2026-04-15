from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from app.database import engine, Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Digital Trainer", lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")

from app.routes.dashboard import router as dashboard_router
from app.routes.sync import router as sync_router
from app.routes.nutrition import router as nutrition_router
from app.routes.training import router as training_router
from app.routes.profile import router as profile_router
from app.routes.analysis import router as analysis_router
app.include_router(dashboard_router)
app.include_router(sync_router)
app.include_router(nutrition_router)
app.include_router(training_router)
app.include_router(profile_router)
app.include_router(analysis_router)