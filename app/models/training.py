import enum
from datetime import date, datetime
from sqlalchemy import String, Integer, Float, Date, DateTime, JSON, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class PlanPhase(str, enum.Enum):
    base = "base"
    build = "build"
    peak = "peak"
    race = "race"
    recovery = "recovery"


class WorkoutType(str, enum.Enum):
    easy = "easy"
    tempo = "tempo"
    interval = "interval"
    long = "long"
    recovery = "recovery"
    rest = "rest"


class WorkoutStatus(str, enum.Enum):
    planned = "planned"
    done = "done"
    skipped = "skipped"
    modified = "modified"


class TrainingPlan(Base):
    __tablename__ = "training_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    athlete_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    phase: Mapped[PlanPhase] = mapped_column(Enum(PlanPhase))
    target_race: Mapped[str | None] = mapped_column(String(200), nullable=True)
    weekly_volume_km: Mapped[float] = mapped_column(Float, default=0.0)
    ai_generated: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    athlete: Mapped["Athlete"] = relationship(back_populates="training_plans")
    workouts: Mapped[list["Workout"]] = relationship(back_populates="plan")


class Workout(Base):
    __tablename__ = "workouts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    date: Mapped[date] = mapped_column(Date)
    type: Mapped[WorkoutType] = mapped_column(Enum(WorkoutType))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(String(1000), default="")
    target_hr_zone: Mapped[int] = mapped_column(Integer, default=2)
    target_pace_min: Mapped[str | None] = mapped_column(String(10), nullable=True)
    target_distance_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    target_duration_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    warmup_min: Mapped[int] = mapped_column(Integer, default=10)
    cooldown_min: Mapped[int] = mapped_column(Integer, default=10)
    intervals_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[WorkoutStatus] = mapped_column(
        Enum(WorkoutStatus), default=WorkoutStatus.planned
    )

    plan: Mapped["TrainingPlan | None"] = relationship(back_populates="workouts")
    result: Mapped["WorkoutResult | None"] = relationship(back_populates="workout")


class WorkoutResult(Base):
    __tablename__ = "workout_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workout_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actual_distance_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_duration_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    avg_hr: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_hr: Mapped[int | None] = mapped_column(Integer, nullable=True)
    avg_pace_min: Mapped[str | None] = mapped_column(String(10), nullable=True)
    avg_cadence: Mapped[int | None] = mapped_column(Integer, nullable=True)
    elevation_gain_m: Mapped[int] = mapped_column(Integer, default=0)
    garmin_activity_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    garmin_raw: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    athlete_notes: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    rpe: Mapped[int | None] = mapped_column(Integer, nullable=True)

    workout: Mapped["Workout | None"] = relationship(back_populates="result")
