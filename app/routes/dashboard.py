from datetime import date, timedelta
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Athlete, HealthMetrics, Workout, WorkoutResult, AIAnalysis

router = APIRouter()

DAY_NAMES = ["ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "ВС"]


async def _get_week_workouts(db: AsyncSession, athlete_id: int):
    """Fetch workouts for the current week and build day → workout mapping."""
    today = date.today()
    week_ago = today - timedelta(days=7)

    result = await db.execute(
        select(Workout)
        .where(Workout.athlete_id == athlete_id)
        .where(Workout.date >= week_ago, Workout.date <= today)
        .order_by(Workout.date)
    )
    workouts = result.scalars().all()

    week_days = {}
    current = week_ago
    while current <= today:
        idx = (current.weekday())  # 0=Mon
        day_name = DAY_NAMES[idx]
        workout_for_day = next((w for w in workouts if w.date == current), None)
        week_days[day_name] = workout_for_day
        current += timedelta(days=1)

    return week_days


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: AsyncSession = Depends(get_db)):
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")

    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    today = date.today()
    week_ago = today - timedelta(days=7)

    health = None
    if athlete:
        health_result = await db.execute(
            select(HealthMetrics)
            .where(HealthMetrics.athlete_id == athlete.id)
            .order_by(HealthMetrics.date.desc())
            .limit(1)
        )
        health = health_result.scalar_one_or_none()

    workouts = []
    if athlete:
        workouts_result = await db.execute(
            select(Workout, WorkoutResult)
            .outerjoin(WorkoutResult)
            .where(Workout.date >= week_ago, Workout.date <= today)
            .order_by(Workout.date)
        )
        workouts = workouts_result.all()

    analysis = None
    if athlete:
        analysis_result = await db.execute(
            select(AIAnalysis)
            .where(AIAnalysis.athlete_id == athlete.id)
            .order_by(AIAnalysis.created_at.desc())
            .limit(1)
        )
        analysis = analysis_result.scalar_one_or_none()

    today_workout = None
    week_days = {}
    if athlete:
        tw_result = await db.execute(
            select(Workout)
            .where(Workout.date == today)
            .limit(1)
        )
        today_workout = tw_result.scalar_one_or_none()
        week_days = await _get_week_workouts(db, athlete.id)

    return templates.TemplateResponse("pages/dashboard.html", {
        "request": request,
        "athlete": athlete,
        "health": health,
        "workouts": workouts,
        "analysis": analysis,
        "today": today,
        "week_ago": week_ago,
        "today_workout": today_workout,
        "week_days": week_days,
    })


# HTMX partial endpoints for async card updates
@router.get("/partials/metric_card", response_class=HTMLResponse)
async def partial_metric_card(request: Request, db: AsyncSession = Depends(get_db)):
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")

    metric_type = request.query_params.get("type", "readiness")
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    health = None
    if athlete:
        health_result = await db.execute(
            select(HealthMetrics)
            .where(HealthMetrics.athlete_id == athlete.id)
            .order_by(HealthMetrics.date.desc())
            .limit(1)
        )
        health = health_result.scalar_one_or_none()

    config = {
        "readiness": {"label": "Готовность", "color": "#50c878", "sublabel": "из 100"},
        "sleep": {"label": "Сон", "color": "#4a9eff", "sublabel": "Deep: --"},
        "hrv": {"label": "HRV (RMSSD)", "color": "#c084fc", "sublabel": "ЧСС покоя: --"},
        "battery": {"label": "Body Battery", "color": "#ffd700", "sublabel": "Стресс: --"},
    }
    cfg = config.get(metric_type, config["readiness"])

    value_map = {
        "readiness": str(health.training_readiness or 0) if health else "0",
        "sleep": f"{(health.total_sleep_min or 0) // 60}ч {(health.total_sleep_min or 0) % 60}м" if health else "0ч 0м",
        "hrv": f"{health.hrv_rmssd:.1f} мс" if health else "0.0 мс",
        "battery": str(health.body_battery or 0) if health else "0",
    }

    sublabel_map = {
        "sleep": f"Deep: {(health.deep_sleep_min or 0) // 60}ч" if health else "Deep: 0ч",
        "hrv": f"ЧСС покоя: {health.resting_hr or 0}" if health else "ЧСС покоя: 0",
        "battery": f"Стресс: {health.stress_score or 0}" if health else "Стресс: 0",
    }

    return templates.TemplateResponse("partials/metric_card.html", {
        "request": request,
        "metric_type": metric_type,
        "label": cfg["label"],
        "value": value_map.get(metric_type, "—"),
        "sublabel": sublabel_map.get(metric_type, cfg["sublabel"]),
        "color": cfg["color"],
    })
