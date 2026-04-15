from datetime import date, timedelta
from fastapi import APIRouter, Depends, Form, Request, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Athlete, TrainingPlan, Workout, WorkoutResult
from app.models.training import WorkoutType, PlanPhase

router = APIRouter()


@router.get("/training", response_class=HTMLResponse)
async def training_page(request: Request, db: AsyncSession = Depends(get_db)):
    """Main training page with plans and workouts."""
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")

    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    today = date.today()
    week_ago = today - timedelta(days=7)

    # Get current active plan
    active_plan = None
    if athlete:
        plan_result = await db.execute(
            select(TrainingPlan)
            .where(TrainingPlan.athlete_id == athlete.id)
            .where(TrainingPlan.start_date <= today)
            .where(TrainingPlan.end_date >= today)
            .order_by(TrainingPlan.created_at.desc())
            .limit(1)
        )
        active_plan = plan_result.scalar_one_or_none()

    # Get workouts for the active plan
    plan_workouts = []
    upcoming_workouts = []
    completed_workouts = []
    if active_plan:
        workouts_result = await db.execute(
            select(Workout)
            .where(Workout.plan_id == active_plan.id)
            .order_by(Workout.date)
        )
        plan_workouts = workouts_result.scalars().all()

        for w in plan_workouts:
            if w.date < today:
                completed_workouts.append(w)
            else:
                upcoming_workouts.append(w)

    # Get recent workout results
    recent_results = {}
    if athlete:
        results_result = await db.execute(
            select(WorkoutResult)
            .join(Workout)
            .where(Workout.athlete_id == athlete.id)
            .order_by(Workout.date.desc())
            .limit(10)
        )
        for r in results_result.scalars().all():
            recent_results[r.workout_id] = r

    return templates.TemplateResponse("pages/training.html", {
        "request": request,
        "athlete": athlete,
        "active_plan": active_plan,
        "plan_workouts": plan_workouts,
        "upcoming_workouts": upcoming_workouts,
        "completed_workouts": completed_workouts,
        "recent_results": recent_results,
        "today": today,
    })


@router.post("/api/training/workout")
async def api_create_workout(
    title: str = Form(...),
    date_str: str = Form(...),
    workout_type: str = Form(...),
    target_hr_zone: int = Form(...),
    target_pace_min: str = Form(None),
    target_distance_km: float = Form(None),
    target_duration_min: int = Form(None),
    warmup_min: int = Form(10),
    cooldown_min: int = Form(10),
    description: str = Form(""),
    plan_id: int = Form(None),
    db: AsyncSession = Depends(get_db),
):
    """Create a new workout."""
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()
    if not athlete:
        raise HTTPException(status_code=404, detail="No athlete profile")

    workout_date = date.fromisoformat(date_str)

    type_map = {
        "easy": WorkoutType.easy,
        "tempo": WorkoutType.tempo,
        "interval": WorkoutType.interval,
        "long": WorkoutType.long,
        "recovery": WorkoutType.recovery,
        "rest": WorkoutType.rest,
    }
    w_type = type_map.get(workout_type, WorkoutType.easy)

    workout = Workout(
        athlete_id=athlete.id,
        plan_id=plan_id,
        date=workout_date,
        type=w_type,
        title=title,
        description=description,
        target_hr_zone=target_hr_zone,
        target_pace_min=target_pace_min,
        target_distance_km=target_distance_km,
        target_duration_min=target_duration_min,
        warmup_min=warmup_min,
        cooldown_min=cooldown_min,
        status="planned",
    )
    db.add(workout)
    await db.commit()
    return {"success": True, "id": workout.id}


@router.post("/api/training/workout/{workout_id}/complete")
async def api_complete_workout(
    workout_id: int,
    actual_distance_km: float = Form(...),
    actual_duration_min: int = Form(...),
    avg_hr: int = Form(0),
    max_hr: int = Form(0),
    avg_pace_min: str = Form(None),
    avg_cadence: int = Form(0),
    elevation_gain_m: int = Form(0),
    rpe: int = Form(5),
    athlete_notes: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    """Mark a workout as completed and save results."""
    workout_result = await db.execute(
        select(Workout).where(Workout.id == workout_id)
    )
    workout = workout_result.scalar_one_or_none()
    if not workout:
        raise HTTPException(status_code=404, detail="Workout not found")

    # Update workout status
    workout.status = "done"

    # Create workout result
    result = WorkoutResult(
        workout_id=workout.id,
        actual_distance_km=actual_distance_km,
        actual_duration_min=actual_duration_min,
        avg_hr=avg_hr,
        max_hr=max_hr,
        avg_pace_min=avg_pace_min,
        avg_cadence=avg_cadence,
        elevation_gain_m=elevation_gain_m,
        rpe=rpe,
        athlete_notes=athlete_notes,
    )
    db.add(result)
    await db.commit()
    return {"success": True, "id": result.id}


@router.post("/api/training/plan")
async def api_create_plan(
    name: str = Form(...),
    start_date_str: str = Form(...),
    end_date_str: str = Form(...),
    phase: str = Form("base"),
    target_race: str = Form(""),
    weekly_volume_km: float = Form(0),
    db: AsyncSession = Depends(get_db),
):
    """Create a new training plan."""
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()
    if not athlete:
        raise HTTPException(status_code=404, detail="No athlete profile")

    phase_map = {
        "base": PlanPhase.base,
        "build": PlanPhase.build,
        "peak": PlanPhase.peak,
        "race": PlanPhase.race,
        "recovery": PlanPhase.recovery,
    }
    p = phase_map.get(phase, PlanPhase.base)

    plan = TrainingPlan(
        athlete_id=athlete.id,
        name=name,
        start_date=date.fromisoformat(start_date_str),
        end_date=date.fromisoformat(end_date_str),
        phase=p,
        target_race=target_race or None,
        weekly_volume_km=weekly_volume_km,
        ai_generated=False,
    )
    db.add(plan)
    await db.commit()
    return {"success": True, "id": plan.id}
