from datetime import date
from fastapi import APIRouter, Depends, Form, Request, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Athlete
from app.models.athlete import TrainingGoal

router = APIRouter()


@router.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request, db: AsyncSession = Depends(get_db)):
    """Render and handle the athlete profile page."""
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")

    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    return templates.TemplateResponse("pages/profile.html", {
        "request": request,
        "athlete": athlete,
        "today": date.today(),
    })


@router.post("/api/profile", response_class=HTMLResponse)
async def api_save_profile(
    request: Request,
    name: str = Form(...),
    date_of_birth: str = Form(...),
    max_heart_rate: int = Form(...),
    resting_heart_rate: int = Form(...),
    lactate_threshold_hr: int = Form(None),
    vo2max: float = Form(None),
    ftp_watts: int = Form(None),
    training_goal: str = Form(...),
    target_race: str = Form(""),
    target_race_date: str = Form(""),
    weekly_hours_target: float = Form(...),
    db: AsyncSession = Depends(get_db),
):
    """Create or update the athlete profile."""
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    dob = date.fromisoformat(date_of_birth)
    target_date = date.fromisoformat(target_race_date) if target_race_date else None

    goal_map = {
        "general_fitness": TrainingGoal.general_fitness,
        "half_marathon": TrainingGoal.half_marathon,
        "marathon": TrainingGoal.marathon,
        "5k": TrainingGoal.km5,
        "10k": TrainingGoal.km10,
    }
    goal = goal_map.get(training_goal, TrainingGoal.general_fitness)

    if athlete:
        # Update existing
        athlete.name = name
        athlete.date_of_birth = dob
        athlete.max_heart_rate = max_heart_rate
        athlete.resting_heart_rate = resting_heart_rate
        athlete.lactate_threshold_hr = lactate_threshold_hr
        athlete.vo2max = vo2max
        athlete.ftp_watts = ftp_watts
        athlete.training_goal = goal
        athlete.target_race = target_race or None
        athlete.target_race_date = target_date
        athlete.weekly_hours_target = weekly_hours_target
    else:
        # Create new
        athlete = Athlete(
            name=name,
            date_of_birth=dob,
            max_heart_rate=max_heart_rate,
            resting_heart_rate=resting_heart_rate,
            lactate_threshold_hr=lactate_threshold_hr,
            vo2max=vo2max,
            ftp_watts=ftp_watts,
            training_goal=goal,
            target_race=target_race or None,
            target_race_date=target_date,
            weekly_hours_target=weekly_hours_target,
        )
        db.add(athlete)

    await db.commit()

    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")
    return templates.TemplateResponse("pages/profile.html", {
        "request": request,
        "athlete": athlete,
        "today": date.today(),
        "saved": True,
    })
