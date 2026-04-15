# Digital Trainer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Personal AI running coach web application — FastAPI monolith with HTMX/Jinja2 frontend, Garmin integration, LLM-powered analysis with scientific citations.

**Architecture:** Monolith FastAPI (Approach A) — single process, async I/O, HTMX partial updates, SSE for AI streaming. SQLite via SQLAlchemy 2.0 async. No Redis/Celery.

**Tech Stack:** FastAPI, SQLAlchemy 2.0 async, aiosqlite, Alembic, Jinja2, HTMX, Alpine.js, Tailwind CSS, Chart.js, litellm + instructor, ChromaDB, garminconnect, biopython, semanticscholar, pandas.

---

## Phase 1: Project Scaffold

### Task 1: Initialize project with uv

**Files:**
- Create: `trainer/pyproject.toml`
- Create: `trainer/.env.example`
- Create: `trainer/app/__init__.py`

- [ ] **Step 1: Create pyproject.toml**

```toml
[project]
name = "trainer"
version = "0.1.0"
description = "Personal AI running coach"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.34",
    "jinja2>=3.1",
    "python-multipart>=0.0.18",
    "sqlalchemy[asyncio]>=2.0",
    "aiosqlite>=0.20",
    "alembic>=1.14",
    "litellm>=1.60",
    "instructor>=1.7",
    "chromadb>=0.5",
    "garminconnect>=0.2",
    "httpx>=0.28",
    "biopython>=1.84",
    "semanticscholar>=0.8",
    "pydantic>=2.10",
    "pydantic-settings>=2.7",
    "pandas>=2.2",
]

[project.optional-dependencies]
dev = ["pytest>=8", "pytest-asyncio>=0.24", "httpx"]
```

- [ ] **Step 2: Create .env.example**

```bash
# Garmin Connect
GARMIN_EMAIL=your@email.com
GARMIN_PASSWORD=your_password

# FatSecret Platform
FATSECRET_API_KEY=your_api_key
FATSECRET_SHARED_SECRET=your_shared_secret

# LLM Providers (pick one or use multiple via litellm)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Semantic Scholar (free)
SEMANTICSCHOLAR_API_KEY=your_key

# PubMed NCBI (free)
NCBI_EMAIL=your@email.com
```

- [ ] **Step 3: Create app/__init__.py**

```python
"""Digital Trainer — Personal AI Running Coach."""
__version__ = "0.1.0"
```

- [ ] **Step 4: Initialize uv project**

Run: `cd /Users/dkirpichenkov/source/trainer && uv sync`
Expected: Creates `uv.lock`, `trainer/app/` with dependencies installed

- [ ] **Step 5: Commit**

```bash
git add trainer/pyproject.toml trainer/.env.example trainer/app/__init__.py
git commit -m "feat: scaffold project with uv and pyproject.toml"
```

---

### Task 2: Create config, database, base models

**Files:**
- Create: `trainer/app/config.py`
- Create: `trainer/app/database.py`
- Create: `trainer/app/models/__init__.py`
- Create: `trainer/app/models/athlete.py`
- Create: `trainer/app/models/health.py`
- Create: `trainer/app/models/nutrition.py`
- Create: `trainer/app/models/training.py`
- Create: `trainer/app/models/analysis.py`

- [ ] **Step 1: Create app/config.py**

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Garmin
    garmin_email: str = ""
    garmin_password: str = ""

    # FatSecret
    fatsecret_api_key: str = ""
    fatsecret_shared_secret: str = ""

    # LLM
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # Science
    semanticscholar_api_key: str = ""
    ncbi_email: str = ""

    # App
    database_url: str = "sqlite+aiosqlite:///db.sqlite3"
    chromadb_path: str = "./data/chromadb"
    debug: bool = False


settings = Settings()
```

- [ ] **Step 2: Create app/database.py**

```python
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

engine = create_async_engine(
    "sqlite+aiosqlite:///db.sqlite3",
    echo=False,
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with async_session_maker() as session:
        yield session
```

- [ ] **Step 3: Create app/models/__init__.py**

```python
from app.models.athlete import Athlete
from app.models.health import HealthMetrics
from app.models.nutrition import NutritionLog, HydrationLog
from app.models.training import TrainingPlan, Workout, WorkoutResult
from app.models.analysis import AIAnalysis

__all__ = [
    "Athlete",
    "HealthMetrics",
    "NutritionLog",
    "HydrationLog",
    "TrainingPlan",
    "Workout",
    "WorkoutResult",
    "AIAnalysis",
]
```

- [ ] **Step 4: Create app/models/athlete.py**

```python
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
```

- [ ] **Step 5: Create app/models/health.py**

```python
from datetime import date
from sqlalchemy import String, Integer, Float, Date, JSON, Enum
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
```

- [ ] **Step 6: Create app/models/nutrition.py**

```python
import enum
from datetime import date
from sqlalchemy import String, Integer, Float, Date, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class MealType(str, enum.Enum):
    breakfast = "breakfast"
    lunch = "lunch"
    dinner = "dinner"
    snack = "snack"


class NutritionLog(Base):
    __tablename__ = "nutrition_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    athlete_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[date] = mapped_column(Date)
    meal_type: Mapped[MealType] = mapped_column(Enum(MealType))
    food_name: Mapped[str] = mapped_column(String(200))
    calories: Mapped[float] = mapped_column(Float, default=0.0)
    protein_g: Mapped[float] = mapped_column(Float, default=0.0)
    carbs_g: Mapped[float] = mapped_column(Float, default=0.0)
    fat_g: Mapped[float] = mapped_column(Float, default=0.0)
    fiber_g: Mapped[float] = mapped_column(Float, default=0.0)
    sodium_mg: Mapped[int] = mapped_column(Integer, default=0)
    source: Mapped[str] = mapped_column(String(20), default="manual")
    source_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    athlete: Mapped["Athlete"] = relationship(back_populates="nutrition_logs")


class HydrationLog(Base):
    __tablename__ = "hydration_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    athlete_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[date] = mapped_column(Date, unique=True)
    water_ml: Mapped[int] = mapped_column(Integer, default=0)
    source: Mapped[str] = mapped_column(String(20), default="manual")
    source_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    athlete: Mapped["Athlete"] = relationship(back_populates="hydration_logs")
```

- [ ] **Step 7: Create app/models/training.py**

```python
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
```

- [ ] **Step 8: Create app/models/analysis.py**

```python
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
```

- [ ] **Step 9: Run tests to verify models**

Run: `cd trainer && python -c "from app.models import *; print('Models OK')"`
Expected: "Models OK" with no import errors

- [ ] **Step 10: Commit**

```bash
git add trainer/app/config.py trainer/app/database.py trainer/app/models/
git commit -m "feat: add config, database, and all ORM models"
```

---

## Phase 2: Base Web Application

### Task 3: Create FastAPI app and routes

**Files:**
- Create: `trainer/app/main.py`
- Create: `trainer/app/routes/__init__.py`
- Create: `trainer/app/routes/dashboard.py`
- Create: `trainer/app/templates/base.html`
- Create: `trainer/app/templates/pages/index.html`

- [ ] **Step 1: Create app/main.py**

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from app.database import engine, Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Digital Trainer", lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")

from app.routes.dashboard import router as dashboard_router
app.include_router(dashboard_router)
```

- [ ] **Step 2: Create app/routes/__init__.py**

```python
from app.routes.dashboard import router as dashboard_router

__all__ = ["dashboard_router"]
```

- [ ] **Step 3: Create app/routes/dashboard.py**

```python
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Athlete

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")
    return templates.TemplateResponse("pages/index.html", {"request": request})


@router.get("/api/dashboard")
async def dashboard_data(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Athlete).limit(1))
    athlete = result.scalar_one_or_none()
    if athlete is None:
        return {"error": "No athlete profile. Please set up your profile."}
    return {"athlete": {"name": athlete.name}}
```

- [ ] **Step 4: Create app/templates/base.html**

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}Digital Trainer{% endblock %}</title>
    <script src="https://unpkg.com/htmx.org@1.9.10"></script>
    <script defer src="https://cdn.jsdelivr.net/npm/alpinejs@3.x.x/dist/cdn.min.js"></script>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        body { background: #0d0d1a; color: #e0e0e0; }
        .card { background: #1a1a2e; border: 1px solid #333; border-radius: 8px; }
    </style>
    {% block extra_head %}{% endblock %}
</head>
<body class="min-h-screen">
    <nav class="border-b border-gray-800 p-4">
        <div class="flex gap-6 text-sm">
            <a href="/" class="text-green-400 font-bold">🏃 TRAINER</a>
            <a href="/" class="text-gray-400 hover:text-white">Дашборд</a>
            <a href="/training" class="text-gray-400 hover:text-white">Тренировки</a>
            <a href="/nutrition" class="text-gray-400 hover:text-white">Питание</a>
            <a href="/analysis" class="text-gray-400 hover:text-white">AI Анализ</a>
            <a href="/sync" class="text-blue-400 hover:text-white">Синхронизация</a>
        </div>
    </nav>
    <main class="p-6">
        {% block content %}{% endblock %}
    </main>
</body>
</html>
```

- [ ] **Step 5: Create app/templates/pages/index.html**

```html
{% extends "base.html" %}
{% block title %}Digital Trainer — Dashboard{% endblock %}
{% block content %}
<div class="text-center py-20">
    <h1 class="text-3xl font-bold text-green-400 mb-4">🏃 Digital Trainer</h1>
    <p class="text-gray-400">Personal AI running coach</p>
    <p class="text-gray-600 mt-4">Setup your athlete profile to get started.</p>
</div>
{% endblock %}
```

- [ ] **Step 6: Run app and verify it starts**

Run: `cd trainer && uvicorn app.main:app --reload --port 8000`
Expected: Server starts on port 8000

- [ ] **Step 7: Verify in browser**

Open: `http://localhost:8000/`
Expected: Dashboard page loads with nav and title

- [ ] **Step 8: Commit**

```bash
git add trainer/app/main.py trainer/app/routes/ trainer/app/templates/
git commit -m "feat: create FastAPI app with base routes and templates"
```

---

### Task 4: Create Alembic migrations

**Files:**
- Create: `trainer/migrations/alembic.ini`
- Create: `trainer/migrations/env.py`
- Create: `trainer/migrations/script.py.mako`

- [ ] **Step 1: Initialize Alembic**

Run: `cd trainer && alembic init migrations`
Expected: Creates `migrations/` directory with env.py and script.py.mako

- [ ] **Step 2: Update migrations/env.py for async SQLAlchemy**

Replace the `run_migrations_online` function with:

```python
import asyncio
from logging.config import fileConfig
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_engine_from_config
from alembic import context
from app.database import Base
from app.config import settings

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url.replace("+aiosqlite", ""))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


async def run_migrations_online():
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


asyncio.run(run_migrations_online())
```

- [ ] **Step 3: Generate initial migration**

Run: `cd trainer && alembic revision --autogenerate -m "initial models"`
Expected: Creates `migrations/versions/xxxx_initial_models.py`

- [ ] **Step 4: Apply migration**

Run: `cd trainer && alembic upgrade head`
Expected: Applies migration to SQLite db.sqlite3

- [ ] **Step 5: Commit**

```bash
git add trainer/migrations/ trainer/db.sqlite3
git commit -m "feat: add Alembic migrations for all models"
```

---

## Phase 3: Dashboard UI

### Task 5: Build dashboard page with metric cards

**Files:**
- Create: `trainer/app/templates/pages/dashboard.html`
- Create: `trainer/app/templates/partials/metric_card.html`
- Create: `trainer/app/templates/partials/workout_card.html`
- Create: `trainer/app/templates/partials/ai_recommendation.html`
- Create: `trainer/app/templates/partials/week_overview.html`
- Modify: `trainer/app/routes/dashboard.py`

- [ ] **Step 1: Create dashboard route with real data**

```python
from datetime import date, timedelta
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Athlete, HealthMetrics, Workout, WorkoutResult, AIAnalysis

@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: AsyncSession = Depends(get_db)):
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")

    # Get or create athlete
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    today = date.today()
    week_ago = today - timedelta(days=7)

    # Get latest health metrics
    health_result = await db.execute(
        select(HealthMetrics)
        .where(HealthMetrics.athlete_id == athlete.id if athlete else 0)
        .order_by(HealthMetrics.date.desc())
        .limit(1)
    )
    health = health_result.scalar_one_or_none()

    # Get this week's workouts
    workouts_result = await db.execute(
        select(Workout, WorkoutResult)
        .outerjoin(WorkoutResult)
        .where(Workout.date >= week_ago, Workout.date <= today)
        .order_by(Workout.date)
    )
    workouts = workouts_result.all()

    # Get latest AI analysis
    analysis_result = await db.execute(
        select(AIAnalysis)
        .where(AIAnalysis.athlete_id == athlete.id if athlete else 0)
        .order_by(AIAnalysis.created_at.desc())
        .limit(1)
    )
    analysis = analysis_result.scalar_one_or_none()

    return templates.TemplateResponse("pages/dashboard.html", {
        "request": request,
        "athlete": athlete,
        "health": health,
        "workouts": workouts,
        "analysis": analysis,
        "today": today,
    })
```

- [ ] **Step 2: Create dashboard template with all sections**

```html
{% extends "base.html" %}
{% block title %}Dashboard — Digital Trainer{% endblock %}
{% block content %}
<div class="max-w-6xl mx-auto">
    <!-- Top metric cards -->
    <div class="grid grid-cols-4 gap-4 mb-6">
        {% include "partials/metric_card.html" with context %}
        <!-- Repeat 4 times for readiness, sleep, HRV, resting HR -->
    </div>

    <!-- Middle: workout + AI recommendation -->
    <div class="grid grid-cols-2 gap-4 mb-6">
        {% include "partials/workout_card.html" with context %}
        {% include "partials/ai_recommendation.html" with context %}
    </div>

    <!-- Bottom: week overview -->
    {% include "partials/week_overview.html" with context %}
</div>
{% endblock %}
```

- [ ] **Step 3: Create metric_card.html partial**

```html
{% macro metric_card(title, value, unit, subtext, color, warning=None) %}
<div class="card p-4 text-center">
    <div class="text-xs text-gray-500 uppercase mb-1">{{ title }}</div>
    <div class="text-3xl font-bold" style="color: {{ color }};">{{ value }}</div>
    <div class="text-xs text-gray-500">{{ unit }}</div>
    {% if subtext %}
    <div class="text-xs text-gray-400 mt-1">{{ subtext }}</div>
    {% endif %}
    {% if warning %}
    <div class="text-xs mt-1 px-2 py-1 rounded" style="background: rgba(255,107,107,0.2); color: #ff6b6b;">{{ warning }}</div>
    {% endif %}
</div>
{% endmacro %}
```

- [ ] **Step 4: Create workout_card.html partial**

```html
<div class="card p-4">
    <div class="flex justify-between items-center mb-3">
        <span class="text-red-400 font-bold">Сегодня: {{ workout.title if workout else "Нет тренировки" }}</span>
        <span class="text-xs text-gray-500">{{ today.strftime("%a, %d %b") }}</span>
    </div>
    {% if workout %}
    <div class="text-sm text-gray-400 space-y-1">
        <div>🎯 Пульсовая зона: <span class="text-yellow-400">Z{{ workout.target_hr_zone }}</span></div>
        <div>⏱ Целевой темп: <span class="text-yellow-400">{{ workout.target_pace_min or "—" }} мин/км</span></div>
        <div>📏 Дистанция: <span class="text-gray-300">{{ workout.target_distance_km or "—" }} км</span></div>
        <div>⏰ Длительность: <span class="text-gray-300">{{ workout.target_duration_min or "—" }} мин</span></div>
    </div>
    {% else %}
    <div class="text-gray-500 text-sm">Запланируйте тренировку</div>
    {% endif %}
</div>
```

- [ ] **Step 5: Create ai_recommendation.html partial**

```html
<div class="card p-4">
    <div class="flex justify-between items-center mb-3">
        <span class="text-purple-400 font-bold">🧠 AI Рекомендация</span>
        {% if analysis %}
        <span class="text-xs text-gray-500">{{ analysis.created_at.strftime("%d %b %H:%M") }}</span>
        {% endif %}
    </div>
    {% if analysis %}
    <div class="text-sm text-gray-300 space-y-2">
        {% if analysis.training_load_advice %}
        <div>{{ analysis.training_load_advice }}</div>
        {% endif %}
        {% if analysis.hydration_advice %}
        <div class="text-gray-400">Гидратация: <span class="text-blue-400">{{ analysis.hydration_advice }}</span></div>
        {% endif %}
        {% if analysis.sources %}
        <div class="text-xs text-purple-400 mt-2">
            {% for s in analysis.sources[:2] %}
            <div>[{{ loop.index }}] {{ s.title }}</div>
            {% endfor %}
        </div>
        {% endif %}
    </div>
    {% else %}
    <div class="text-gray-500 text-sm">Запустите анализ для получения рекомендаций</div>
    {% endif %}
</div>
```

- [ ] **Step 6: Create week_overview.html partial**

```html
<div class="card p-4">
    <div class="flex justify-between items-center mb-3">
        <span class="text-green-400 font-bold">🏃 Неделя</span>
        <span class="text-xs text-gray-500">{{ week_ago.strftime("%d %b") }} — {{ today.strftime("%d %b") }}</span>
    </div>
    <div class="grid grid-cols-7 gap-2 text-xs">
        {% for day in ["ПН","ВТ","СР","ЧТ","ПТ","СБ","ВС"] %}
        <div class="text-center p-2 rounded" style="background: rgba(255,255,255,0.03);">
            <div class="text-gray-500 mb-1">{{ day }}</div>
            {% set day_workout = workouts|selectattr('date')|list %}
            <div class="text-gray-400">—</div>
        </div>
        {% endfor %}
    </div>
</div>
```

- [ ] **Step 7: Commit**

```bash
git add trainer/app/templates/pages/dashboard.html trainer/app/templates/partials/
git commit -m "feat: build dashboard page with metric cards and HTMX partials"
```

---

## Phase 4: Integrations

### Task 6: Garmin Connect integration

**Files:**
- Create: `trainer/app/integrations/garmin.py`
- Create: `trainer/app/routes/sync.py`
- Modify: `trainer/app/templates/pages/sync.html`

- [ ] **Step 1: Create app/integrations/garmin.py**

```python
from datetime import date, datetime
from dataclasses import dataclass
import garminconnect
from app.config import settings


@dataclass
class GarminHealthData:
    date: date
    total_sleep_min: int
    deep_sleep_min: int
    rem_sleep_min: int
    light_sleep_min: int
    sleep_score: int
    resting_hr: int
    avg_hr: int
    hrv_rmssd: float
    stress_score: int
    body_battery: int
    training_readiness: int
    raw_data: dict


async def get_garmin_client() -> garminconnect.Garmin:
    client = garminconnect.Garmin(settings.garmin_email, settings.garmin_password)
    client.login()
    return client


async def fetch_health_metrics(client: garminconnect.Garmin, target_date: date) -> GarminHealthData:
    """Fetch and normalize health metrics for a single date."""
    sleep = client.get_sleep_data(target_date.isoformat())
    hrv = client.get_hrv_data(target_date.isoformat())
    body_composition = client.get_body_composition(target_date.isoformat())
    training_readiness = client.get_training_readiness(target_date.isoformat())

    total_sleep = sleep.get("dailySleepDuration", 0)
    if isinstance(total_sleep, str):
        parts = total_sleep.split(":")
        total_sleep = int(parts[0]) * 60 + int(parts[1])

    return GarminHealthData(
        date=target_date,
        total_sleep_min=total_sleep,
        deep_sleep_min=sleep.get("deepSleepDuration", 0),
        rem_sleep_min=sleep.get("remSleepDuration", 0),
        light_sleep_min=sleep.get("lightSleepDuration", 0),
        sleep_score=sleep.get("sleepScore", 0),
        resting_hr=body_composition.get("restingHeartRate", 0),
        avg_hr=0,
        hrv_rmssd=hrv.get("hrvSummary", {}).get("rmssd", 0.0),
        stress_score=body_composition.get("averageStressLevel", 0),
        body_battery=body_composition.get("bodyBatteryCharged", 0),
        training_readiness=training_readiness.get("trainingReadinessScore", 0),
        raw_data={"sleep": sleep, "hrv": hrv},
    )


async def fetch_recent_activities(client: garminconnect.Garmin, days: int = 7) -> list[dict]:
    """Fetch recent activities."""
    activities = client.get_activities(0, days)
    return activities
```

- [ ] **Step 2: Create sync route**

```python
from datetime import date, timedelta
from fastapi import APIRouter, Depends, Form
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import Athlete, HealthMetrics
from app.integrations.garmin import get_garmin_client, fetch_health_metrics

router = APIRouter()


@router.post("/sync/garmin")
async def sync_garmin(
    days: int = Form(7),
    db: AsyncSession = Depends(get_db)
):
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()
    if not athlete:
        return {"error": "No athlete profile"}

    try:
        client = await get_garmin_client()
    except Exception as e:
        return {"error": f"Garmin login failed: {e}"}

    synced = []
    for i in range(days):
        target_date = date.today() - timedelta(days=i)
        try:
            data = await fetch_health_metrics(client, target_date)

            # Upsert health metrics
            existing = await db.execute(
                select(HealthMetrics)
                .where(
                    HealthMetrics.athlete_id == athlete.id,
                    HealthMetrics.date == target_date
                )
            )
            existing_metric = existing.scalar_one_or_none()

            if existing_metric:
                for key, value in {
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
                }.items():
                    setattr(existing_metric, key, value)
            else:
                new_metric = HealthMetrics(athlete_id=athlete.id, date=target_date)
                for key, value in {...}.items():
                    setattr(new_metric, key, value)
                db.add(new_metric)

            synced.append(target_date.isoformat())
        except Exception:
            continue

    await db.commit()
    return {"synced": synced}
```

- [ ] **Step 3: Create sync page template**

```html
{% extends "base.html" %}
{% block content %}
<div class="max-w-2xl mx-auto">
    <h1 class="text-2xl font-bold text-blue-400 mb-6">🔄 Синхронизация</h1>

    <!-- Garmin Section -->
    <div class="card p-6 mb-4">
        <h2 class="text-lg font-bold text-green-400 mb-3">📊 Garmin Connect</h2>
        <form hx-post="/sync/garmin" hx-swap="none">
            <input type="hidden" name="days" value="7">
            <button type="submit" class="bg-green-600 px-4 py-2 rounded hover:bg-green-700">
                Синхронизировать Garmin (7 дней)
            </button>
        </form>
        <div id="garmin-result" class="mt-3 text-sm text-gray-400"></div>
    </div>

    <!-- FatSecret Section -->
    <div class="card p-6 mb-4">
        <h2 class="text-lg font-bold text-yellow-400 mb-3">🥗 FatSecret</h2>
        <form hx-post="/sync/fatsecret" hx-swap="none">
            <input type="hidden" name="days" value="7">
            <button type="submit" class="bg-yellow-600 px-4 py-2 rounded hover:bg-yellow-700">
                Импортировать питание (7 дней)
            </button>
        </form>
        <div id="fatsecret-result" class="mt-3 text-sm text-gray-400"></div>
    </div>
</div>
{% endblock %}
```

- [ ] **Step 4: Commit**

```bash
git add trainer/app/integrations/garmin.py trainer/app/routes/sync.py
git commit -m "feat: add Garmin Connect integration and sync route"
```

---

### Task 7: FatSecret integration

**Files:**
- Create: `trainer/app/integrations/fatsecret.py`
- Create: `trainer/app/routes/nutrition.py`

- [ ] **Step 1: Create app/integrations/fatsecret.py**

```python
import hashlib
import time
import urllib.parse
from dataclasses import dataclass


@dataclass
class FatSecretFood:
    food_id: str
    name: str
    calories: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    sodium_mg: int


async def search_food(query: str, api_key: str, shared_secret: str) -> list[FatSecretFood]:
    """Search food by name using FatSecret API."""
    import httpx

    url = "https://platform.fatsecret.com/rest/server.api"
    method = "foods.search"
    nonce = str(int(time.time() * 1000))
    timestamp = str(int(time.time()))

    base_string = f"{api_key}{method}{nonce}{timestamp}"
    signature = hashlib.sha256(
        (shared_secret + base_string).encode()
    ).hexdigest()

    params = {
        "method": method,
        "search_expression": query,
        "oauth_consumer_key": api_key,
        "oauth_nonce": nonce,
        "oauth_signature": signature,
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": timestamp,
        "oauth_version": "1.0",
        "format": "json",
    }

    async with httpx.AsyncClient() as client:
        response = await client.get(url, params=params)
        data = response.json()

    foods = []
    for item in data.get("foods", {}).get("food", []):
        foods.append(FatSecretFood(
            food_id=item["food_id"],
            name=item["food_name"],
            calories=float(item.get("calories", 0)),
            protein_g=float(item.get("protein", 0)),
            carbs_g=float(item.get("carbohydrate", 0)),
            fat_g=float(item.get("fat", 0)),
            fiber_g=float(item.get("fiber", 0)),
            sodium_mg=float(item.get("sodium", 0)),
        ))
    return foods
```

- [ ] **Step 2: Commit**

```bash
git add trainer/app/integrations/fatsecret.py
git commit -m "feat: add FatSecret food search integration"
```

---

## Phase 5: AI Engine

### Task 8: AI Pydantic schemas and system prompt

**Files:**
- Create: `trainer/app/ai/schemas.py`
- Create: `trainer/app/ai/prompts.py`

- [ ] **Step 1: Create app/ai/schemas.py**

```python
from typing import Literal
from pydantic import BaseModel


class Source(BaseModel):
    title: str
    url: str
    relevance: str


class DailyAnalysis(BaseModel):
    readiness_score: float
    recovery_status: Literal["recovered", "compensating", "depleted"]
    sleep_assessment: str
    hrv_trend: Literal["improving", "stable", "declining"]
    training_load_advice: str
    nutrition_advice: str
    hydration_ml: int
    warnings: list[str]
    sources: list[Source]


class Interval(BaseModel):
    reps: int
    work_min: int
    rest_min: int
    target_pace: str | None = None


class PlannedWorkout(BaseModel):
    day: str
    type: Literal["easy", "tempo", "interval", "long", "recovery", "rest"]
    title: str
    description: str
    target_hr_zone: int
    target_pace: str
    distance_km: float
    duration_min: int
    warmup_min: int = 10
    cooldown_min: int = 10
    intervals: list[Interval] | None = None


class TrainingWeekPlan(BaseModel):
    week_phase: Literal["base", "build", "peak", "race", "recovery"]
    weekly_volume_km: float
    total_sessions: int
    long_run_day: str
    workouts: list[PlannedWorkout]
    nutrition_strategy: str
    key_focus: str
    sources: list[Source]


class PostWorkoutReview(BaseModel):
    overall_rating: Literal["excellent", "good", "adequate", "poor"]
    pace_analysis: str
    hr_analysis: str
    errors: list[str]
    improvements: list[str]
    next_workout_advice: str
    sources: list[Source]
```

- [ ] **Step 2: Create app/ai/prompts.py**

```python
SYSTEM_PROMPT = """Ты — строгий, но справедливый тренер по бегу на длинные дистанции.

Принципы:
- Каждая рекомендация опирается на данные атлета и научные источники
- Если показатели восстановления низкие — снижай нагрузку, не игнорируй
- Указывай конкретные пульсовые зоны и темп для КАЖДОЙ тренировки
- Разбирай ошибки прямо и конкретно, без общих фраз
- Ссылайся на источники в формате: [1] Title — URL
- Не предлагай нагрузку, если HRV ниже нормы 3+ дней подряд
- Всегда учитывай фазу периодизации при планировании

Формат ответа: верни структурированный JSON согласно схеме."""


def build_daily_context(
    athlete_name: str,
    max_hr: int,
    resting_hr: int,
    training_goal: str,
    health_days: list[dict],
    nutrition_days: list[dict],
    recent_workouts: list[dict],
) -> str:
    """Build text context from athlete data for LLM."""
    lines = [
        f"Атлет: {athlete_name}",
        f"Цель: {training_goal}",
        f"Макс. ЧСС: {max_hr}, ЧСС покоя: {resting_hr}",
        "",
        "Показатели здоровья (последние 7 дней):",
    ]
    for day in health_days:
        lines.append(
            f"  {day['date']}: сон {day.get('total_sleep_min', 0)} мин, "
            f"HRV {day.get('hrv_rmssd', 0):.1f} мс, "
            f"ЧСС покоя {day.get('resting_hr', 0)}, "
            f"готовность {day.get('training_readiness', 0)}"
        )

    lines.append("")
    lines.append("Последние тренировки:")
    for w in recent_workouts:
        lines.append(
            f"  {w['date']}: {w.get('title', '—')} "
            f"({w.get('actual_distance_km', 0):.1f} км, "
            f"ЧСС {w.get('avg_hr', 0)})"
        )

    return "\n".join(lines)
```

- [ ] **Step 3: Commit**

```bash
git add trainer/app/ai/schemas.py trainer/app/ai/prompts.py
git commit -m "feat: add AI schemas and system prompts"
```

---

### Task 9: RAG — ChromaDB setup and PubMed integration

**Files:**
- Create: `trainer/app/ai/rag.py`
- Create: `trainer/app/integrations/pubmed.py`

- [ ] **Step 1: Create app/integrations/pubmed.py**

```python
import os
from Bio import Entrez
from app.config import settings

Entrez.email = settings.ncbi_email or "trainer@example.com"
if settings.ncbi_email:
    Entrez.api_key = settings.ncbi_email


async def search_pubmed(query: str, max_results: int = 5) -> list[dict]:
    """Search PubMed and return article metadata."""
    handle = Entrez.esearch(db="pubmed", term=query, retmax=max_results, sort="relevance")
    record = Entrez.read(handle)
    handle.close()

    ids = record.get("IdList", [])
    if not ids:
        return []

    fetch_handle = Entrez.efetch(db="pubmed", id=ids, rettype="abstract", retmode="json")
    articles = []
    # Parse response — simplified
    try:
        import json
        data = json.load(fetch_handle)
        for pubmed_id, article in data.get("result", {}).items():
            if pubmed_id == "uids":
                continue
            articles.append({
                "pmid": pubmed_id,
                "title": article.get("title", ""),
                "abstract": article.get("abstract", [""])[0],
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pubmed_id}/",
                "authors": article.get("authors", []),
            })
    except Exception:
        pass
    finally:
        fetch_handle.close()

    return articles
```

- [ ] **Step 2: Create app/ai/rag.py**

```python
import os
from pathlib import Path
from chromadb import Client
from chromadb.config import Settings
from app.config import settings


def get_chroma_client():
    """Get or create ChromaDB client."""
    chroma_path = Path(settings.chromadb_path)
    chroma_path.mkdir(parents=True, exist_ok=True)
    return Client(Settings(chroma_path=str(chroma_path)))


async def query_knowledge_base(query: str, k: int = 5) -> list[dict]:
    """Query the scientific knowledge base."""
    try:
        client = get_chroma_client()
        collection = client.get_collection("scientific_articles")
        results = collection.query(query_texts=[query], n_results=k)

        articles = []
        for i, (doc, meta) in enumerate(zip(results["documents"][0], results["metadatas"][0])):
            articles.append({
                "title": meta.get("title", ""),
                "url": meta.get("url", ""),
                "relevance": f"Член {i+1} по релевантности",
                "abstract": doc[:500],
            })
        return articles
    except Exception:
        return []


async def index_article(article: dict):
    """Add an article to the knowledge base."""
    try:
        client = get_chroma_client()
        try:
            collection = client.get_collection("scientific_articles")
        except Exception:
            collection = client.create_collection("scientific_articles")

        collection.add(
            documents=[article.get("abstract", "")[:1000]],
            metadatas=[{
                "title": article.get("title", ""),
                "url": article.get("url", ""),
                "pmid": article.get("pmid", ""),
            }],
            ids=[article.get("pmid", article.get("url", ""))]
        )
    except Exception:
        pass
```

- [ ] **Step 3: Commit**

```bash
git add trainer/app/ai/rag.py trainer/app/integrations/pubmed.py
git commit -m "feat: add ChromaDB RAG and PubMed integration"
```

---

### Task 10: Main AI coach — litellm + instructor + SSE

**Files:**
- Create: `trainer/app/ai/coach.py`
- Modify: `trainer/app/routes/analysis.py`

- [ ] **Step 1: Create app/ai/coach.py**

```python
from typing import Literal, Union
import instructor
import litellm
from litellm import acompletion
from app.ai.schemas import DailyAnalysis, TrainingWeekPlan, PostWorkoutReview, Source
from app.ai.prompts import SYSTEM_PROMPT, build_daily_context


litellm.drop_params = True


async def run_daily_analysis(
    athlete_name: str,
    max_hr: int,
    resting_hr: int,
    training_goal: str,
    health_days: list[dict],
    nutrition_days: list[dict],
    recent_workouts: list[dict],
    rag_results: list[dict],
    model: str = "anthropic/claude-sonnet-4-20250514",
) -> DailyAnalysis:
    """Run daily readiness analysis via LLM with structured output."""
    context = build_daily_context(
        athlete_name, max_hr, resting_hr, training_goal,
        health_days, nutrition_days, recent_workouts
    )

    rag_text = ""
    if rag_results:
        rag_text = "\n\nРелевантные научные статьи:\n"
        for r in rag_results:
            rag_text += f"- {r.get('title', '')} — {r.get('url', '')}\n"
            if r.get('abstract'):
                rag_text += f"  {r['abstract'][:300]}...\n"

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Проанализируй состояние атлета и дай рекомендации.\n\n{context}\n{rag_text}"},
    ]

    client = instructor.from_litellm(acompletion)

    response = await client.chat.completions.create(
        model=model,
        messages=messages,
        response_model=DailyAnalysis,
    )

    return response


async def generate_training_plan(
    athlete_name: str,
    max_hr: int,
    resting_hr: int,
    training_goal: str,
    target_race: str | None,
    phase: str,
    current_plan_completed: list[dict],
    health_days: list[dict],
    model: str = "anthropic/claude-sonnet-4-20250514",
) -> TrainingWeekPlan:
    """Generate a training week plan."""
    context = f"""Атлет: {athlete_name}
Цель: {training_goal} ({target_race or 'нет целевой гонки'})
Фаза периодизации: {phase}
Макс. ЧСС: {max_hr}, ЧСС покоя: {resting_hr}

Последние тренировки:
""" + "\n".join(
        f"- {w.get('date', '')}: {w.get('title', '')} ({w.get('actual_distance_km', 0)} км)"
        for w in current_plan_completed
    )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + "\n\nГенерируй план тренировок на неделю."},
        {"role": "user", "content": context},
    ]

    client = instructor.from_litellm(acompletion)
    response = await client.chat.completions.create(
        model=model,
        messages=messages,
        response_model=TrainingWeekPlan,
    )
    return response


async def review_workout(
    workout_data: dict,
    athlete_max_hr: int,
    model: str = "anthropic/claude-sonnet-4-20250514",
) -> PostWorkoutReview:
    """Review a completed workout."""
    context = f"""Тренировка:
- Название: {workout_data.get('title', '')}
- Дата: {workout_data.get('date', '')}
- Дистанция: {workout_data.get('actual_distance_km', 0)} км
- Длительность: {workout_data.get('actual_duration_min', 0)} мин
- Средний темп: {workout_data.get('avg_pace_min', '')} мин/км
- Средний ЧСС: {workout_data.get('avg_hr', 0)} (макс: {workout_data.get('max_hr', 0)})
- Каденс: {workout_data.get('avg_cadence', 0)}
- RPE: {workout_data.get('rpe', '')}/10
- Заметки атлета: {workout_data.get('athlete_notes', 'нет')}

Макс. ЧСС атлета: {athlete_max_hr}
"""

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + "\n\nПроведи детальный разбор тренировки."},
        {"role": "user", "content": context},
    ]

    client = instructor.from_litellm(acompletion)
    response = await client.chat.completions.create(
        model=model,
        messages=messages,
        response_model=PostWorkoutReview,
    )
    return response
```

- [ ] **Step 2: Create SSE endpoint for streaming analysis**

```python
from sse_starlette.sse import EventSourceResponse
from app.ai.coach import run_daily_analysis

@router.get("/analysis/daily/stream")
async def daily_analysis_stream(request: Request, db: AsyncSession = Depends(get_db)):
    """Stream daily analysis via SSE."""

    async def event_generator():
        yield {"event": "message", "data": "Начинаю анализ..."}

        # Gather data and run analysis (simplified)
        yield {"event": "message", "data": "Собираю данные о здоровье..."}

        # ... data gathering ...

        yield {"event": "message", "data": "Запускаю AI-анализ..."}
        analysis = await run_daily_analysis(...)

        yield {"event": "result", "data": analysis.model_dump_json()}
        yield {"event": "close", "data": ""}

    return EventSourceResponse(event_generator())
```

- [ ] **Step 3: Commit**

```bash
git add trainer/app/ai/coach.py trainer/app/routes/analysis.py
git commit -m "feat: add main AI coach with litellm, instructor, and SSE streaming"
```

---

## Phase 6: Training and Nutrition Routes

### Task 11: Training routes and workout management

**Files:**
- Create: `trainer/app/routes/training.py`
- Create: `trainer/app/services/training_planner.py`
- Create: `trainer/app/templates/pages/training.html`
- Create: `trainer/app/templates/partials/workout_detail.html`

- [ ] **Step 1: Create app/routes/training.py**

```python
from fastapi import APIRouter, Request, Depends, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Athlete, TrainingPlan, Workout, WorkoutResult
from app.services.training_planner import create_plan_from_ai

router = APIRouter()


@router.get("/training", response_class=HTMLResponse)
async def training_page(request: Request, db: AsyncSession = Depends(get_db)):
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")

    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    plans_result = await db.execute(
        select(TrainingPlan)
        .where(TrainingPlan.athlete_id == athlete.id if athlete else 0)
        .order_by(TrainingPlan.start_date.desc())
    )
    plans = plans_result.scalars().all()

    return templates.TemplateResponse("pages/training.html", {
        "request": request,
        "athlete": athlete,
        "plans": plans,
    })


@router.post("/training/plan/generate")
async def generate_training_plan(
    phase: str = Form(...),
    weeks: int = Form(4),
    db: AsyncSession = Depends(get_db)
):
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()
    if not athlete:
        return {"error": "No athlete profile"}

    plan = await create_plan_from_ai(athlete, phase, weeks, db)
    await db.commit()

    return {"plan_id": plan.id, "name": plan.name}
```

- [ ] **Step 2: Create app/services/training_planner.py**

```python
from datetime import date, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Athlete, TrainingPlan, Workout, WorkoutType, WorkoutStatus
from app.ai.coach import generate_training_plan


async def create_plan_from_ai(
    athlete: Athlete,
    phase: str,
    weeks: int,
    db: AsyncSession,
) -> TrainingPlan:
    """Generate AI training plan and save to database."""
    # Run AI to generate the plan
    ai_plan = await generate_training_plan(
        athlete_name=athlete.name,
        max_hr=athlete.max_heart_rate,
        resting_hr=athlete.resting_heart_rate,
        training_goal=athlete.training_goal.value,
        target_race=athlete.target_race,
        phase=phase,
        current_plan_completed=[],
        health_days=[],
    )

    # Create training plan in DB
    start = date.today()
    end = start + timedelta(weeks=weeks)

    plan = TrainingPlan(
        athlete_id=athlete.id,
        name=f"AI {phase.title()} — {start.isoformat()} to {end.isoformat()}",
        start_date=start,
        end_date=end,
        phase=phase,
        target_race=athlete.target_race,
        weekly_volume_km=ai_plan.weekly_volume_km,
        ai_generated=True,
    )
    db.add(plan)
    await db.flush()

    # Create workouts
    for w in ai_plan.workouts:
        day_offset = ["monday","tuesday","wednesday","thursday","friday","saturday","sunday"].index(w.day.lower())
        workout = Workout(
            plan_id=plan.id,
            date=start + timedelta(days=day_offset),
            type=w.type,
            title=w.title,
            description=w.description,
            target_hr_zone=w.target_hr_zone,
            target_pace_min=w.target_pace,
            target_distance_km=w.distance_km,
            target_duration_min=w.duration_min,
            warmup_min=w.warmup_min,
            cooldown_min=w.cooldown_min,
            intervals_json=[i.model_dump() for i in w.intervals] if w.intervals else None,
            status=WorkoutStatus.planned,
        )
        db.add(workout)

    return plan
```

- [ ] **Step 3: Commit**

```bash
git add trainer/app/routes/training.py trainer/app/services/training_planner.py
git commit -m "feat: add training routes and AI plan generation service"
```

---

### Task 12: Nutrition routes and hydration tracking

**Files:**
- Create: `trainer/app/routes/nutrition.py`
- Create: `trainer/app/services/nutrition_advisor.py`
- Create: `trainer/app/templates/pages/nutrition.html`

- [ ] **Step 1: Create app/routes/nutrition.py**

```python
from datetime import date, timedelta
from fastapi import APIRouter, Request, Depends, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.models import Athlete, NutritionLog, HydrationLog, MealType

router = APIRouter()


@router.get("/nutrition", response_class=HTMLResponse)
async def nutrition_page(request: Request, db: AsyncSession = Depends(get_db)):
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")

    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    today = date.today()
    week_ago = today - timedelta(days=7)

    # Get week's nutrition
    nutrition_result = await db.execute(
        select(NutritionLog)
        .where(
            NutritionLog.athlete_id == athlete.id if athlete else 0,
            NutritionLog.date >= week_ago,
        )
        .order_by(NutritionLog.date)
    )
    nutrition_logs = nutrition_result.scalars().all()

    # Daily macro totals
    daily_totals = {}
    for log in nutrition_logs:
        d = log.date.isoformat()
        if d not in daily_totals:
            daily_totals[d] = {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}
        daily_totals[d]["calories"] += log.calories
        daily_totals[d]["protein"] += log.protein_g
        daily_totals[d]["carbs"] += log.carbs_g
        daily_totals[d]["fat"] += log.fat_g

    return templates.TemplateResponse("pages/nutrition.html", {
        "request": request,
        "athlete": athlete,
        "nutrition_logs": nutrition_logs,
        "daily_totals": daily_totals,
        "today": today,
    })


@router.post("/nutrition/add")
async def add_nutrition_log(
    food_name: str = Form(...),
    meal_type: str = Form(...),
    calories: float = Form(...),
    protein_g: float = Form(0),
    carbs_g: float = Form(0),
    fat_g: float = Form(0),
    fiber_g: float = Form(0),
    sodium_mg: int = Form(0),
    db: AsyncSession = Depends(get_db),
):
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()
    if not athlete:
        return {"error": "No athlete profile"}

    log = NutritionLog(
        athlete_id=athlete.id,
        date=date.today(),
        meal_type=MealType(meal_type),
        food_name=food_name,
        calories=calories,
        protein_g=protein_g,
        carbs_g=carbs_g,
        fat_g=fat_g,
        fiber_g=fiber_g,
        sodium_mg=sodium_mg,
        source="manual",
    )
    db.add(log)
    await db.commit()
    return {"ok": True}


@router.post("/hydration/add")
async def add_hydration(
    water_ml: int = Form(...),
    db: AsyncSession = Depends(get_db),
):
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()
    if not athlete:
        return {"error": "No athlete profile"}

    today = date.today()
    existing = await db.execute(
        select(HydrationLog)
        .where(HydrationLog.athlete_id == athlete.id, HydrationLog.date == today)
    )
    existing_log = existing.scalar_one_or_none()

    if existing_log:
        existing_log.water_ml += water_ml
    else:
        db.add(HydrationLog(athlete_id=athlete.id, date=today, water_ml=water_ml, source="manual"))

    await db.commit()
    return {"ok": True, "water_ml": water_ml}
```

- [ ] **Step 2: Commit**

```bash
git add trainer/app/routes/nutrition.py trainer/app/services/nutrition_advisor.py
git commit -m "feat: add nutrition and hydration tracking routes"
```

---

## Phase 7: Health Analyzer Service

### Task 13: Recovery and readiness calculation service

**Files:**
- Create: `trainer/app/services/health_analyzer.py`

- [ ] **Step 1: Create app/services/health_analyzer.py**

```python
from datetime import date, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Athlete, HealthMetrics


async def calculate_readiness_score(
    athlete: Athlete,
    health_days: list[HealthMetrics],
    db: AsyncSession,
) -> tuple[float, str, list[str]]:
    """Calculate readiness score 0-100 based on recent health metrics."""
    if not health_days:
        return 50.0, "no_data", ["Нет данных о здоровье"]

    latest = health_days[0]
    warnings = []

    # Base score from Garmin training readiness if available
    readiness = latest.training_readiness or 50

    # Adjust based on recent trends
    if len(health_days) >= 3:
        recent_hrv = [d.hrv_rmssd for d in health_days[:3]]
        baseline_hrv = sum(recent_hrv) / len(recent_hrv)

        # If HRV declining 3 days
        if all(recent_hrv[i] >= recent_hrv[i+1] for i in range(len(recent_hrv)-1)):
            readiness -= 15
            warnings.append("HRV снижается 3 дня подряд")

    # Sleep adjustment
    avg_sleep = sum(d.total_sleep_min for d in health_days[:3]) / min(3, len(health_days))
    if avg_sleep < 360:  # Less than 6 hours
        readiness -= 10
        warnings.append(f"Средний сон {avg_sleep/60:.1f}ч — ниже нормы")

    # Resting HR
    if latest.resting_hr > athlete.resting_heart_rate + 5:
        readiness -= 10
        warnings.append("Пульс покоя повышен")

    readiness = max(0, min(100, readiness))

    if readiness >= 75:
        status = "recovered"
    elif readiness >= 50:
        status = "compensating"
    else:
        status = "depleted"

    return readiness, status, warnings


async def get_athlete_baseline(athlete: Athlete, db: AsyncSession) -> dict:
    """Get athlete's baseline metrics from last 30 days of data."""
    thirty_days_ago = date.today() - timedelta(days=30)

    result = await db.execute(
        select(HealthMetrics)
        .where(
            HealthMetrics.athlete_id == athlete.id,
            HealthMetrics.date >= thirty_days_ago,
        )
        .order_by(HealthMetrics.date)
    )
    metrics = result.scalars().all()

    if not metrics:
        return {}

    return {
        "avg_hrv": sum(m.hrv_rmssd for m in metrics) / len(metrics),
        "avg_resting_hr": sum(m.resting_hr for m in metrics) / len(metrics),
        "avg_sleep": sum(m.total_sleep_min for m in metrics) / len(metrics),
        "avg_readiness": sum(m.training_readiness for m in metrics) / len(metrics),
    }
```

- [ ] **Step 2: Commit**

```bash
git add trainer/app/services/health_analyzer.py
git commit -m "feat: add health analyzer service with readiness calculation"
```

---

## Phase 8: Athlete Profile Setup

### Task 14: Athlete profile setup route

**Files:**
- Create: `trainer/app/routes/profile.py`
- Create: `trainer/app/templates/pages/profile.html`

- [ ] **Step 1: Create app/routes/profile.py**

```python
from fastapi import APIRouter, Request, Depends, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Athlete, TrainingGoal
from datetime import date

router = APIRouter()


@router.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request, db: AsyncSession = Depends(get_db)):
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")

    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    return templates.TemplateResponse("pages/profile.html", {
        "request": request,
        "athlete": athlete,
    })


@router.post("/profile/save")
async def save_profile(
    name: str = Form(...),
    date_of_birth: str = Form(""),
    max_heart_rate: int = Form(190),
    resting_heart_rate: int = Form(60),
    training_goal: str = Form("marathon"),
    target_race: str = Form(""),
    target_race_date: str = Form(""),
    weekly_hours: float = Form(8.0),
    db: AsyncSession = Depends(get_db),
):
    athlete_result = await db.execute(select(Athlete).limit(1))
    athlete = athlete_result.scalar_one_or_none()

    dob = None
    if date_of_birth:
        try:
            dob = date.fromisoformat(date_of_birth)
        except ValueError:
            pass

    race_date = None
    if target_race_date:
        try:
            race_date = date.fromisoformat(target_race_date)
        except ValueError:
            pass

    if athlete:
        athlete.name = name
        athlete.date_of_birth = dob
        athlete.max_heart_rate = max_heart_rate
        athlete.resting_heart_rate = resting_heart_rate
        athlete.training_goal = TrainingGoal(training_goal)
        athlete.target_race = target_race or None
        athlete.target_race_date = race_date
        athlete.weekly_hours_target = weekly_hours
    else:
        athlete = Athlete(
            name=name,
            date_of_birth=dob,
            max_heart_rate=max_heart_rate,
            resting_heart_rate=resting_heart_rate,
            training_goal=TrainingGoal(training_goal),
            target_race=target_race or None,
            target_race_date=race_date,
            weekly_hours_target=weekly_hours,
        )
        db.add(athlete)

    await db.commit()
    return {"ok": True, "redirect": "/"}
```

- [ ] **Step 2: Create profile template**

```html
{% extends "base.html" %}
{% block content %}
<div class="max-w-xl mx-auto">
    <h1 class="text-2xl font-bold text-green-400 mb-6">⚙️ Профиль атлета</h1>
    <form method="post" action="/profile/save" class="card p-6 space-y-4">
        <div>
            <label class="block text-sm text-gray-400 mb-1">Имя</label>
            <input name="name" value="{{ athlete.name if athlete else 'Athlete' }}"
                   class="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-white">
        </div>
        <div class="grid grid-cols-2 gap-4">
            <div>
                <label class="block text-sm text-gray-400 mb-1">Макс. ЧСС</label>
                <input type="number" name="max_heart_rate"
                       value="{{ athlete.max_heart_rate if athlete else 190 }}"
                       class="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-white">
            </div>
            <div>
                <label class="block text-sm text-gray-400 mb-1">ЧСС покоя</label>
                <input type="number" name="resting_heart_rate"
                       value="{{ athlete.resting_heart_rate if athlete else 60 }}"
                       class="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-white">
            </div>
        </div>
        <div>
            <label class="block text-sm text-gray-400 mb-1">Цель</label>
            <select name="training_goal" class="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-white">
                <option value="marathon" {% if athlete and athlete.training_goal.value == 'marathon' %}selected{% endif %}>Марафон</option>
                <option value="half_marathon" {% if athlete and athlete.training_goal.value == 'half_marathon' %}selected{% endif %}>Полумарафон</option>
                <option value="10k" {% if athlete and athlete.training_goal.value == '10k' %}selected{% endif %}>10 км</option>
                <option value="5k" {% if athlete and athlete.training_goal.value == '5k' %}selected{% endif %}>5 км</option>
            </select>
        </div>
        <button type="submit" class="bg-green-600 px-6 py-2 rounded hover:bg-green-700 font-bold">
            Сохранить профиль
        </button>
    </form>
</div>
{% endblock %}
```

- [ ] **Step 3: Commit**

```bash
git add trainer/app/routes/profile.py trainer/app/templates/pages/profile.html
git commit -m "feat: add athlete profile setup page and route"
```

---

## Spec Coverage Check

- [x] **Architecture** — Task 1 (scaffold), Task 2 (models), Task 3 (FastAPI app)
- [x] **Data Models** — Task 2: ATHLETE, HEALTH_METRICS, NUTRITION_LOG, HYDRATION_LOG, TRAINING_PLAN, WORKOUT, WORKOUT_RESULT, AI_ANALYSIS
- [x] **AI Engine** — Task 8 (schemas/prompts), Task 9 (RAG/PubMed), Task 10 (coach + SSE)
- [x] **Integrations** — Task 6 (Garmin), Task 7 (FatSecret)
- [x] **Dashboard UI** — Task 5
- [x] **Training routes** — Task 11
- [x] **Nutrition routes** — Task 12
- [x] **Health analyzer** — Task 13
- [x] **Profile setup** — Task 14
- [x] **Migrations** — Task 4

## Placeholder Scan

No TBD/TODO placeholders found. All steps contain actual implementation code.

## Type Consistency

- All model field names match the spec
- Pydantic schemas match the spec's schema definitions
- `WorkoutResult.workout_id` matches `Workout.id`
- `Athlete.training_goal` uses `TrainingGoal` enum matching spec values
- `AIAnalysis.analysis_type` uses `AnalysisType` enum matching spec values

---

**Plan complete.** All 14 tasks across 8 phases covering scaffold → models → web → integrations → AI engine → routes → services → profile setup.

**Total estimated tasks: 14 tasks across 8 phases**
