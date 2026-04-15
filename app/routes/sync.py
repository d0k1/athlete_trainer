from datetime import date, timedelta
from fastapi import APIRouter, Depends, Form, Request, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Athlete, HealthMetrics
from app.integrations.garmin import get_garmin_client, fetch_health_metrics, fetch_recent_activities

router = APIRouter()


@router.post("/sync/garmin")
async def sync_garmin(
    days: int = Form(7),
    db: AsyncSession = Depends(get_db)
):
    """Sync health metrics from Garmin Connect for the specified number of days."""
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()
    if not athlete:
        raise HTTPException(status_code=404, detail="No athlete profile. Create one first at /profile.")

    try:
        client = get_garmin_client()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Garmin login failed: {e}")

    synced = []
    errors = []

    for i in range(days):
        target_date = date.today() - timedelta(days=i)
        try:
            data = fetch_health_metrics(client, target_date)
            if data is None:
                continue

            # Upsert health metrics
            existing = await db.execute(
                select(HealthMetrics).where(
                    HealthMetrics.athlete_id == athlete.id,
                    HealthMetrics.date == target_date
                )
            )
            existing_metric = existing.scalar_one_or_none()

            update_fields = {
                "total_sleep_min": data.total_sleep_min,
                "deep_sleep_min": data.deep_sleep_min,
                "rem_sleep_min": data.rem_sleep_min,
                "light_sleep_min": data.light_sleep_min,
                "sleep_score": data.sleep_score,
                "resting_hr": data.resting_hr,
                "avg_hr": data.avg_hr,
                "hrv_rmssd": data.hrv_rmssd,
                "stress_score": data.stress_score,
                "body_battery": data.body_battery,
                "training_readiness": data.training_readiness,
                "raw_data": data.raw_data,
                "source": "garmin",
            }

            if existing_metric:
                for key, value in update_fields.items():
                    setattr(existing_metric, key, value)
            else:
                new_metric = HealthMetrics(
                    athlete_id=athlete.id,
                    date=target_date,
                    **update_fields
                )
                db.add(new_metric)

            synced.append(target_date.isoformat())
        except Exception as e:
            errors.append(f"{target_date.isoformat()}: {str(e)}")
            continue

    await db.commit()
    return {"synced": synced, "errors": errors}


@router.get("/sync", response_class=HTMLResponse)
async def sync_page(request: Request):
    """Render the sync page."""
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")
    return templates.TemplateResponse("pages/sync.html", {"request": request})
