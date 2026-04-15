from datetime import date
from fastapi import APIRouter, Depends, Form, Request, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Athlete, NutritionLog, HydrationLog
from app.integrations.fatsecret import search_food, get_food_details

router = APIRouter()


@router.get("/nutrition", response_class=HTMLResponse)
async def nutrition_page(request: Request, db: AsyncSession = Depends(get_db)):
    """Render the nutrition page with food log and search."""
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")

    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    today = date.today()
    week_ago = today

    nutrition_logs = []
    if athlete:
        logs_result = await db.execute(
            select(NutritionLog)
            .where(NutritionLog.athlete_id == athlete.id)
            .where(NutritionLog.date == today)
            .order_by(NutritionLog.meal_type)
        )
        nutrition_logs = logs_result.scalars().all()

    hydration = None
    if athlete:
        h_result = await db.execute(
            select(HydrationLog)
            .where(HydrationLog.athlete_id == athlete.id)
            .where(HydrationLog.date == today)
        )
        hydration = h_result.scalar_one_or_none()

    # Calculate daily totals
    total_calories = sum(log.calories or 0 for log in nutrition_logs)
    total_protein = sum(log.protein_g or 0 for log in nutrition_logs)
    total_carbs = sum(log.carbs_g or 0 for log in nutrition_logs)
    total_fat = sum(log.fat_g or 0 for log in nutrition_logs)

    return templates.TemplateResponse("pages/nutrition.html", {
        "request": request,
        "athlete": athlete,
        "nutrition_logs": nutrition_logs,
        "hydration": hydration,
        "today": today,
        "total_calories": total_calories,
        "total_protein": total_protein,
        "total_carbs": total_carbs,
        "total_fat": total_fat,
    })


@router.get("/api/nutrition/search")
async def api_nutrition_search(q: str, db: AsyncSession = Depends(get_db)):
    """Search for foods via FatSecret API."""
    if len(q) < 2:
        return {"results": []}

    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()
    if not athlete:
        return {"error": "No athlete profile"}

    try:
        results = await search_food(q)
        return {
            "results": [
                {
                    "food_id": f.food_id,
                    "name": f.name,
                    "calories": f.calories,
                    "protein_g": f.protein_g,
                    "carbs_g": f.carbs_g,
                    "fat_g": f.fat_g,
                }
                for f in results[:10]
            ]
        }
    except ValueError as e:
        return {"error": str(e)}
    except Exception as e:
        return {"error": f"Search failed: {e}"}


@router.post("/api/nutrition/log")
async def api_add_nutrition_log(
    food_id: str = Form(...),
    food_name: str = Form(...),
    meal_type: str = Form(...),
    calories: float = Form(...),
    protein_g: float = Form(...),
    carbs_g: float = Form(...),
    fat_g: float = Form(...),
    fiber_g: float = Form(0),
    sodium_mg: float = Form(0),
    db: AsyncSession = Depends(get_db),
):
    """Add a nutrition log entry."""
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()
    if not athlete:
        raise HTTPException(status_code=404, detail="No athlete profile")

    log = NutritionLog(
        athlete_id=athlete.id,
        date=date.today(),
        meal_type=meal_type,
        food_name=food_name,
        calories=calories,
        protein_g=protein_g,
        carbs_g=carbs_g,
        fat_g=fat_g,
        fiber_g=fiber_g,
        sodium_mg=sodium_mg,
    )
    db.add(log)
    await db.commit()
    return {"success": True, "id": log.id}


@router.post("/api/nutrition/hydration")
async def api_add_hydration(
    water_ml: int = Form(...),
    db: AsyncSession = Depends(get_db),
):
    """Log hydration (water intake in ml)."""
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()
    if not athlete:
        raise HTTPException(status_code=404, detail="No athlete profile")

    today = date.today()

    # Upsert hydration
    existing = await db.execute(
        select(HydrationLog)
        .where(HydrationLog.athlete_id == athlete.id, HydrationLog.date == today)
    )
    existing_hydration = existing.scalar_one_or_none()

    if existing_hydration:
        existing_hydration.water_ml = (existing_hydration.water_ml or 0) + water_ml
    else:
        hydration = HydrationLog(
            athlete_id=athlete.id,
            date=today,
            water_ml=water_ml,
            source="manual",
        )
        db.add(hydration)

    await db.commit()
    return {"success": True}
