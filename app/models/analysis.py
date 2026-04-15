import enum
from datetime import date, datetime
from sqlalchemy import String, Integer, Float, Date, DateTime, Text, JSON, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class AnalysisType(str, enum.Enum):
    daily = "daily"
    weekly = "weekly"
    post_workout = "post_workout"
    plan = "plan"


class RecoveryStatus(str, enum.Enum):
    recovered = "recovered"
    compensating = "compensating"
    depleted = "depleted"


class AIAnalysis(Base):
    __tablename__ = "ai_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    athlete_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[date] = mapped_column(Date)
    analysis_type: Mapped[AnalysisType] = mapped_column(Enum(AnalysisType))
    readiness_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    recovery_status: Mapped[RecoveryStatus | None] = mapped_column(
        Enum(RecoveryStatus), nullable=True
    )
    training_load_advice: Mapped[str | None] = mapped_column(Text, nullable=True)
    nutrition_advice: Mapped[str | None] = mapped_column(Text, nullable=True)
    hydration_advice: Mapped[str | None] = mapped_column(Text, nullable=True)
    sleep_advice: Mapped[str | None] = mapped_column(Text, nullable=True)
    sources: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    llm_model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    prompt_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    raw_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    athlete: Mapped["Athlete"] = relationship(back_populates="analyses")
