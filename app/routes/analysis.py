"""
AI Analysis routes with SSE streaming.
"""
from datetime import date
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Athlete, AIAnalysis
from app.ai.coach import analyze_daily, generate_weekly_plan, review_workout

router = APIRouter()


@router.get("/analysis", response_class=HTMLResponse)
async def analysis_page(request: Request, db: AsyncSession = Depends(get_db)):
    """Render the AI analysis page."""
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")

    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    # Get recent analyses
    analyses = []
    if athlete:
        result = await db.execute(
            select(AIAnalysis)
            .where(AIAnalysis.athlete_id == athlete.id)
            .order_by(AIAnalysis.created_at.desc())
            .limit(20)
        )
        analyses = list(result.scalars().all())

    return templates.TemplateResponse("pages/analysis.html", {
        "request": request,
        "athlete": athlete,
        "analyses": analyses,
        "today": date.today(),
    })


@router.get("/analysis/daily", response_class=StreamingResponse)
async def analysis_daily_stream(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """SSE stream for daily readiness analysis."""
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    if not athlete:
        raise HTTPException(status_code=404, detail="No athlete profile")

    async def event_generator():
        async for chunk in analyze_daily(db, athlete.id):
            yield chunk

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/analysis/daily")
async def trigger_daily_analysis(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Trigger a new daily analysis (runs async, returns immediately)."""
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    if not athlete:
        raise HTTPException(status_code=404, detail="No athlete profile")

    # Store placeholder - the actual analysis is streamed
    return {"status": "started", "message": "Analysis started. Results will appear shortly."}


@router.get("/analysis/weekly/stream", response_class=StreamingResponse)
async def analysis_weekly_stream(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """SSE stream for weekly plan generation."""
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    if not athlete:
        raise HTTPException(status_code=404, detail="No athlete profile")

    async def event_generator():
        async for chunk in generate_weekly_plan(db, athlete.id):
            yield chunk

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/analysis/workout/{workout_id}/stream", response_class=StreamingResponse)
async def analysis_workout_stream(
    request: Request,
    workout_id: int,
    db: AsyncSession = Depends(get_db),
):
    """SSE stream for post-workout review."""
    async def event_generator():
        async for chunk in review_workout(db, workout_id):
            yield chunk

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
