from typing import Literal, Optional
from pydantic import BaseModel, Field


class Source(BaseModel):
    """Scientific source with citation."""
    title: str = Field(description="Article or study title")
    url: str = Field(description="Direct URL to the source")
    relevance: str = Field(description="Why this source is relevant to the analysis")


class DailyAnalysis(BaseModel):
    """Daily readiness and recovery analysis."""
    readiness_score: float = Field(ge=0, le=100, description="Overall readiness score 0-100")
    recovery_status: Literal["recovered", "compensating", "depleted"] = Field(
        description="Current recovery state based on HRV, sleep, stress"
    )
    sleep_assessment: str = Field(description="Brief assessment of last night's sleep quality")
    hrv_trend: Literal["improving", "stable", "declining"] = Field(
        description="HRV trend over the past 7 days"
    )
    training_load_advice: str = Field(
        description="Concrete recommendation for today's training load"
    )
    nutrition_advice: str = Field(
        description="Nutrition recommendations based on today's training"
    )
    hydration_ml: int = Field(ge=0, description="Recommended daily water intake in ml")
    warnings: list[str] = Field(
        default_factory=list,
        description="Specific warnings such as 'HRV below baseline for 3+ days'"
    )
    sources: list[Source] = Field(
        default_factory=list,
        description="Scientific citations backing the analysis"
    )


class Interval(BaseModel):
    """A single interval within a workout."""
    reps: int = Field(ge=1, description="Number of repetitions")
    work_min: int = Field(ge=1, description="Work duration in minutes")
    rest_min: int = Field(ge=0, description="Rest duration in minutes between reps")
    target_pace: Optional[str] = Field(
        None,
        description="Target pace for this interval, e.g. '4:30' min/km"
    )


class PlannedWorkout(BaseModel):
    """A single planned workout for a day."""
    day: str = Field(description="Day name, e.g. 'monday'")
    type: Literal["easy", "tempo", "interval", "long", "recovery", "rest"] = Field(
        description="Workout type"
    )
    title: str = Field(description="Descriptive title, e.g. 'Tempo run 8km'")
    description: str = Field(description="Detailed description with warmup/cooldown")
    target_hr_zone: int = Field(ge=1, le=5, description="Target heart rate zone 1-5")
    target_pace: str = Field(description="Target pace as 'M:SS' min/km")
    distance_km: float = Field(ge=0, description="Target distance in km")
    duration_min: int = Field(ge=0, description="Estimated duration in minutes")
    warmup_min: int = Field(default=10, ge=0, description="Warmup duration in minutes")
    cooldown_min: int = Field(default=10, ge=0, description="Cooldown duration in minutes")
    intervals: list[Interval] | None = Field(
        default=None,
        description="Interval structure if type is 'interval'"
    )


class TrainingWeekPlan(BaseModel):
    """A full week of training with multiple workouts."""
    week_phase: Literal["base", "build", "peak", "race", "recovery"] = Field(
        description="Current periodization phase"
    )
    weekly_volume_km: float = Field(ge=0, description="Total planned volume in km")
    total_sessions: int = Field(ge=0, description="Number of training sessions this week")
    long_run_day: str = Field(description="Day of the week for the long run, e.g. 'sunday'")
    workouts: list[PlannedWorkout] = Field(
        description="List of planned workouts for the week"
    )
    nutrition_strategy: str = Field(
        description="Carbohydrate and protein strategy for the week"
    )
    key_focus: str = Field(
        description="Main training focus for the week"
    )
    sources: list[Source] = Field(
        default_factory=list,
        description="Scientific citations for periodization approach"
    )


class PostWorkoutReview(BaseModel):
    """Post-workout analysis and error breakdown."""
    overall_rating: Literal["excellent", "good", "adequate", "poor"] = Field(
        description="Overall workout quality rating"
    )
    pace_analysis: str = Field(
        description="Analysis of pace vs. target, with specific deviations"
    )
    hr_analysis: str = Field(
        description="Heart rate response vs. expected zones"
    )
    errors: list[str] = Field(
        description="Specific mistakes made during the workout"
    )
    improvements: list[str] = Field(
        description="Actionable recommendations for next workout"
    )
    next_workout_advice: str = Field(
        description="Concrete advice for the next planned session"
    )
    sources: list[Source] = Field(
        default_factory=list,
        description="Scientific references supporting the analysis"
    )


class WeeklySummary(BaseModel):
    """Weekly training and recovery summary."""
    week_number: int = Field(description="Week number relative to target race")
    total_volume_km: float = Field(description="Actual completed volume in km")
    planned_volume_km: float = Field(description="Planned volume for the week")
    session_count: int = Field(description="Number of completed sessions")
    recovery_score: float = Field(ge=0, le=100, description="Average recovery score")
    hrv_trend: Literal["improving", "stable", "declining"] = Field(
        description="Weekly HRV trend"
    )
    training_load: Literal["under", "optimal", "over"] = Field(
        description="Was the training load appropriate"
    )
    recommendations: list[str] = Field(
        description="Recommendations for next week"
    )
    sources: list[Source] = Field(default_factory=list)
