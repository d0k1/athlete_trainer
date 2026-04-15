from datetime import date
from sqlalchemy import String, Integer, Float, Date, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class HealthMetrics(Base):
    __tablename__ = "health_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    athlete_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[date] = mapped_column(Date, unique=True)
    total_sleep_min: Mapped[int] = mapped_column(Integer, default=0)
    deep_sleep_min: Mapped[int] = mapped_column(Integer, default=0)
    rem_sleep_min: Mapped[int] = mapped_column(Integer, default=0)
    light_sleep_min: Mapped[int] = mapped_column(Integer, default=0)
    sleep_score: Mapped[int] = mapped_column(Integer, default=0)
    resting_hr: Mapped[int] = mapped_column(Integer, default=0)
    avg_hr: Mapped[int] = mapped_column(Integer, default=0)
    hrv_rmssd: Mapped[float] = mapped_column(Float, default=0.0)
    stress_score: Mapped[int] = mapped_column(Integer, default=0)
    body_battery: Mapped[int] = mapped_column(Integer, default=0)
    training_readiness: Mapped[int] = mapped_column(Integer, default=0)
    source: Mapped[str] = mapped_column(String(20), default="manual")
    raw_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    athlete: Mapped["Athlete"] = relationship(back_populates="health_metrics")
