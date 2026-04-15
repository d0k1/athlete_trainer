from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Athlete

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")
    return templates.TemplateResponse("pages/index.html", {"request": request})


@router.get("/api/dashboard")
async def dashboard_data(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Athlete).limit(1))
    athlete = result.scalar_one_or_none()
    if athlete is None:
        return {"error": "No athlete profile. Please set up your profile."}
    return {"athlete": {"name": athlete.name}}