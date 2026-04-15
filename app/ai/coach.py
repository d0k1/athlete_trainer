"""
AI Coach — litellm + instructor + SSE streaming.
"""
import json
from datetime import date, timedelta
from typing import AsyncIterator, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.config import settings
from app.models import Athlete, HealthMetrics, NutritionLog, HydrationLog, Workout, WorkoutResult, AIAnalysis
from app.models.analysis import AnalysisType, RecoveryStatus
from app.ai.schemas import (
    DailyAnalysis,
    TrainingWeekPlan,
    PostWorkoutReview,
    Source,
    WeeklySummary,
)
from app.ai.prompts import (
    build_daily_analysis_prompt,
    build_weekly_plan_prompt,
    build_post_workout_review_prompt,
)
from app.services.rag import rag_search
from app.services.health_analyzer import get_recovery_summary


def get_litellm_client():
    """Get configured litellm client."""
    try:
        import litellm
        litellm.drop_params = True
        return litellm
    except ImportError:
        return None


async def analyze_with_llm(
    prompt: str,
    response_model: type,
    model: str = "gpt-4o-mini",
    stream: bool = True,
) -> AsyncIterator[str] | tuple:
    """
    Send a prompt to LLM via litellm and yield streaming response.

    Returns SSE stream if stream=True, otherwise returns parsed response.
    """
    litellm = get_litellm_client()
    if litellm is None:
        raise RuntimeError("litellm not installed. Run: uv add litellm instructor")

    # Determine API key based on model
    api_key = None
    if "gpt" in model:
        api_key = settings.openai_api_key
    elif "claude" in model:
        api_key = settings.anthropic_api_key

    try:
        if stream:
            # Streaming response
            response = await litellm.acompletion(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                api_key=api_key,
                stream=True,
            )
            return _stream_response(response)
        else:
            # Non-streaming with instructor
            import instructor
            client = instructor.from_litellm(litellm.acompletion)

            def completion(messages, **kwargs):
                return client.chat.completions.create(
                    model=model,
                    messages=messages,
                    api_key=api_key,
                    **kwargs,
                )

            response = await instructor acompletion(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                response_model=response_model,
            )
            return None, response
    except Exception as e:
        raise RuntimeError(f"LLM call failed: {e}")


async def _stream_response(response) -> AsyncIterator[str]:
    """Yield chunks from a streaming LLM response."""
    async for chunk in response:
        if chunk.choices and chunk.choices[0].delta.content:
            content = chunk.choices[0].delta.content
            yield f"data: {json.dumps({'token': content})}\n\n"
    yield "data: {\"done\": true}\n\n"


async def analyze_daily(
    db: AsyncSession,
    athlete_id: int,
) -> AsyncIterator[str]:
    """
    Perform daily readiness analysis with SSE streaming.
    Yields SSE-formatted tokens.
    """
    # Gather context
    athlete_result = await db.execute(select(Athlete).where(Athlete.id == athlete_id))
    athlete = athlete_result.scalar_one_or_none()

    today = date.today()
    week_ago = today - timedelta(days=7)

    health_result = await db.execute(
        select(HealthMetrics)
        .where(HealthMetrics.athlete_id == athlete_id)
        .where(HealthMetrics.date >= week_ago)
        .order_by(HealthMetrics.date.desc())
    )
    health_metrics = list(health_result.scalars().all())

    nutrition_result = await db.execute(
        select(NutritionLog)
        .where(NutritionLog.athlete_id == athlete_id)
        .where(NutritionLog.date == today)
    )
    nutrition_logs = list(nutrition_result.scalars().all())

    hydration_result = await db.execute(
        select(HydrationLog)
        .where(HydrationLog.athlete_id == athlete_id)
        .where(HydrationLog.date == today)
    )
    hydration_logs = list(hydration_result.scalars().all())

    workout_result = await db.execute(
        select(WorkoutResult)
        .join(Workout)
        .where(Workout.athlete_id == athlete_id)
        .where(Workout.date >= week_ago)
    )
    workout_results = list(workout_result.scalars().all())

    # RAG search
    rag_query = "HRV recovery training readiness marathon"
    rag_sources = await rag_search(rag_query, top_k=5)

    # Build prompt
    prompt = build_daily_analysis_prompt(
        athlete=athlete,
        health_metrics=health_metrics,
        nutrition_logs=nutrition_logs,
        hydration_logs=hydration_logs,
        workout_results=workout_results,
        rag_sources=rag_sources,
    )

    # Recovery summary
    recovery = await get_recovery_summary(db, athlete_id, days=7)

    # Stream header info
    yield f"data: {json.dumps({'type': 'recovery', 'data': recovery})}\n\n"

    # Stream LLM response
    litellm = get_litellm_client()
    if litellm is None:
        yield f"data: {json.dumps({'error': 'litellm not installed'})}\n\n"
        return

    try:
        model = "gpt-4o-mini"
        api_key = settings.openai_api_key

        response = await litellm.acompletion(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            api_key=api_key,
            stream=True,
        )

        async for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                yield f"data: {json.dumps({'token': content})}\n\n"

        yield "data: {\"done\": true}\n\n"

    except Exception as e:
        yield f"data: {json.dumps({'error': str(e)})}\n\n"


async def generate_weekly_plan(
    db: AsyncSession,
    athlete_id: int,
) -> AsyncIterator[str]:
    """Generate a training week plan with SSE streaming."""
    athlete_result = await db.execute(select(Athlete).where(Athlete.id == athlete_id))
    athlete = athlete_result.scalar_one_or_none()

    if not athlete:
        yield f"data: {json.dumps({'error': 'No athlete profile'})}\n\n"
        return

    today = date.today()
    week_ago = today - timedelta(days=7)

    health_result = await db.execute(
        select(HealthMetrics)
        .where(HealthMetrics.athlete_id == athlete_id)
        .where(HealthMetrics.date >= week_ago)
        .order_by(HealthMetrics.date.desc())
    )
    health_metrics = list(health_result.scalars().all())

    completed_result = await db.execute(
        select(Workout)
        .where(Workout.athlete_id == athlete_id)
        .where(Workout.date >= week_ago)
        .where(Workout.status == "done")
    )
    completed_workouts = list(completed_result.scalars().all())

    results_result = await db.execute(
        select(WorkoutResult)
        .join(Workout)
        .where(Workout.athlete_id == athlete_id)
    )
    workout_results = list(results_result.scalars().all())

    rag_sources = await rag_search("training periodization marathon weekly plan", top_k=5)

    prompt = build_weekly_plan_prompt(
        athlete=athlete,
        health_metrics=health_metrics,
        completed_workouts=completed_workouts,
        workout_results=workout_results,
        rag_sources=rag_sources,
    )

    litellm = get_litellm_client()
    if litellm is None:
        yield f"data: {json.dumps({'error': 'litellm not installed'})}\n\n"
        return

    try:
        model = "gpt-4o-mini"
        api_key = settings.openai_api_key

        response = await litellm.acompletion(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            api_key=api_key,
            stream=True,
        )

        async for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                yield f"data: {json.dumps({'token': content})}\n\n"

        yield "data: {\"done\": true}\n\n"

    except Exception as e:
        yield f"data: {json.dumps({'error': str(e)})}\n\n"


async def review_workout(
    db: AsyncSession,
    workout_id: int,
) -> AsyncIterator[str]:
    """Review a completed workout with SSE streaming."""
    workout_result = await db.execute(select(Workout).where(Workout.id == workout_id))
    workout = workout_result.scalar_one_or_none()

    if not workout:
        yield f"data: {json.dumps({'error': 'Workout not found'})}\n\n"
        return

    athlete_result = await db.execute(select(Athlete).where(Athlete.id == workout.athlete_id))
    athlete = athlete_result.scalar_one_or_none()

    result_result = await db.execute(select(WorkoutResult).where(WorkoutResult.workout_id == workout_id))
    workout_result_obj = result_result.scalar_one_or_none()

    today = date.today()
    week_ago = today - timedelta(days=7)

    health_result = await db.execute(
        select(HealthMetrics)
        .where(HealthMetrics.athlete_id == workout.athlete_id)
        .where(HealthMetrics.date >= week_ago)
    )
    health_metrics = list(health_result.scalars().all())

    rag_sources = await rag_search("post-workout analysis running performance", top_k=5)

    prompt = build_post_workout_review_prompt(
        athlete=athlete,
        workout=workout,
        workout_result=workout_result_obj,
        health_metrics=health_metrics,
        rag_sources=rag_sources,
    )

    litellm = get_litellm_client()
    if litellm is None:
        yield f"data: {json.dumps({'error': 'litellm not installed'})}\n\n"
        return

    try:
        model = "gpt-4o-mini"
        api_key = settings.openai_api_key

        response = await litellm.acompletion(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            api_key=api_key,
            stream=True,
        )

        async for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                yield f"data: {json.dumps({'token': content})}\n\n"

        yield "data: {\"done\": true}\n\n"

    except Exception as e:
        yield f"data: {json.dumps({'error': str(e)})}\n\n"
