import enum
from datetime import date, datetime
from sqlalchemy import String, Integer, Float, Date, DateTime, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class TrainingGoal(str, enum.Enum):
    general_fitness = "general_fitness"
    half_marathon = "half_marathon"
    marathon = "marathon"
    five_k = "5k"
    ten_k = "10k"


class Athlete(Base):
    __tablename__ = "athletes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), default="Athlete")
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=True)
    max_heart_rate: Mapped[int] = mapped_column(Integer, default=190)
    resting_heart_rate: Mapped[int] = mapped_column(Integer, default=60)
    lactate_threshold_hr: Mapped[int | None] = mapped_column(Integer, nullable=True)
    vo2max: Mapped[float | None] = mapped_column(Float, nullable=True)
    ftp_watts: Mapped[int | None] = mapped_column(Integer, nullable=True)
    training_goal: Mapped[TrainingGoal] = mapped_column(
        Enum(TrainingGoal), default=TrainingGoal.marathon
    )
    target_race: Mapped[str | None] = mapped_column(String(200), nullable=True)
    target_race_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    weekly_hours_target: Mapped[float] = mapped_column(Float, default=8.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    health_metrics: Mapped[list["HealthMetrics"]] = relationship(back_populates="athlete")
    nutrition_logs: Mapped[list["NutritionLog"]] = relationship(back_populates="athlete")
    hydration_logs: Mapped[list["HydrationLog"]] = relationship(back_populates="athlete")
    training_plans: Mapped[list["TrainingPlan"]] = relationship(back_populates="athlete")
    analyses: Mapped[list["AIAnalysis"]] = relationship(back_populates="athlete")
