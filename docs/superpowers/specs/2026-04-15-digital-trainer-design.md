---
name: Digital Trainer — Design Specification
date: 2026-04-15
status: approved
---

# Digital Trainer — Design Specification

## Summary

Personal web application for a strict AI running coach. Daily analysis of wearable health metrics (sleep, resting HR, HRV), nutrition import from FatSecret, and evidence-based training plan generation powered by LLM reasoning with scientific literature citations (PubMed, Semantic Scholar).

Target: marathon/half-marathon runner. Single-user personal project.

## Decisions

| Parameter | Choice |
|---|---|
| Sport | Running / Marathon |
| Audience | Personal (single user) |
| Wearable | Garmin Connect |
| LLM | Multi-provider via litellm |
| Frontend | HTMX + Jinja2 + Tailwind CSS + Alpine.js |
| Database | SQLite (aiosqlite) |
| Architecture | Monolith (FastAPI) |

## Architecture

**Approach A: Monolith** — everything in a single FastAPI process. No Redis, no Celery, no separate workers. Async I/O for external API calls. SSE for streaming AI responses.

If background task reliability becomes necessary later, migrate to Approach C (asyncio.Task) or B (ARQ + Redis).

### Project Structure

```
trainer/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app, lifespan, routes mount
│   ├── config.py            # Pydantic Settings (env vars)
│   ├── database.py          # SQLAlchemy async engine + session
│   │
│   ├── models/              # SQLAlchemy ORM models
│   │   ├── athlete.py       # Profile, parameters, goals
│   │   ├── health.py        # Sleep, HR, HRV, stress
│   │   ├── nutrition.py     # Meals, macros
│   │   ├── training.py      # Plans, workouts, results
│   │   └── analysis.py      # AI analyses, recommendations
│   │
│   ├── routes/              # HTMX endpoints (return HTML fragments)
│   │   ├── dashboard.py     # Main dashboard
│   │   ├── health.py        # Health metrics
│   │   ├── nutrition.py     # Nutrition and hydration
│   │   ├── training.py      # Training plans
│   │   ├── analysis.py      # AI analysis and recommendations
│   │   └── sync.py          # Garmin/FatSecret import
│   │
│   ├── services/            # Business logic
│   │   ├── health_analyzer.py   # Recovery calculation, readiness
│   │   ├── training_planner.py  # Training plan generation
│   │   └── nutrition_advisor.py # Nutrition recommendations
│   │
│   ├── integrations/        # External API clients
│   │   ├── garmin.py        # garminconnect client
│   │   ├── fatsecret.py     # FatSecret API client
│   │   └── pubmed.py        # PubMed / Semantic Scholar
│   │
│   ├── ai/                  # LLM and RAG
│   │   ├── coach.py         # Main AI coach (litellm + instructor)
│   │   ├── prompts.py       # System prompts
│   │   ├── schemas.py       # Pydantic schemas for structured output
│   │   └── rag.py           # ChromaDB + scientific literature search
│   │
│   └── templates/           # Jinja2 templates
│       ├── base.html        # Base layout (HTMX, Alpine, Tailwind)
│       ├── partials/        # HTMX fragments
│       └── pages/           # Full pages
│
├── migrations/              # Alembic migrations
├── static/                  # CSS, JS, images
├── tests/                   # pytest
├── pyproject.toml           # uv dependencies
├── .env                     # API keys, config
└── db.sqlite3               # SQLite database
```

### Tech Stack

| Domain | Technology |
|---|---|
| Backend | FastAPI 0.115+ |
| ORM | SQLAlchemy 2.0 (async) |
| DB driver | aiosqlite |
| Migrations | Alembic |
| Frontend | HTMX + Jinja2 + Tailwind CSS |
| Interactivity | Alpine.js (minimal) |
| Charts | Chart.js |
| LLM | litellm + instructor |
| Structured output | Pydantic v2 (via instructor) |
| Vector DB | ChromaDB (file-based) |
| Garmin | garminconnect |
| Nutrition | fatsecret + openfoodfacts |
| Science | biopython + semanticscholar |
| Settings | pydantic-settings |
| HTTP client | httpx (async) |
| Data processing | pandas |
| Package manager | uv |

### Data Flow

1. **Import**: Garmin API → health metrics → SQLite. FatSecret API → meals/macros → SQLite. Manual entry → workout/result → SQLite.
2. **Analysis** (on demand or scheduled): SQLite (last 7 days) → context for LLM. RAG ChromaDB → relevant scientific articles. LLM (litellm) → structured analysis (instructor/Pydantic).
3. **Output**: Recovery analysis → load recommendations. Training week plan → with HR zones and pace targets. Nutrition/hydration advice → with scientific citations. Post-workout review → error analysis.
4. **Display**: HTMX partials → dashboard in browser. SSE endpoint → real-time AI response streaming.

## Data Models

### ATHLETE

| Field | Type | Notes |
|---|---|---|
| id | int PK | |
| name | str | |
| date_of_birth | date | |
| max_heart_rate | int | |
| resting_heart_rate | int | |
| lactate_threshold_hr | int | optional |
| vo2max | float | optional |
| ftp_watts | int | optional |
| training_goal | enum | general_fitness, half_marathon, marathon, 5k, 10k |
| target_race | str | optional |
| target_race_date | date | optional |
| weekly_hours_target | float | |
| garmin_email | str | via .env (pydantic-settings) |
| garmin_password | str | via .env (pydantic-settings) |
| fatsecret_api_key | str | via .env (pydantic-settings) |
| fatsecret_shared_secret | str | via .env (pydantic-settings) |
| created_at | datetime | |

### HEALTH_METRICS

| Field | Type | Notes |
|---|---|---|
| id | int PK | |
| athlete_id | int FK → ATHLETE | |
| date | date | unique per athlete |
| total_sleep_min | int | |
| deep_sleep_min | int | |
| rem_sleep_min | int | |
| light_sleep_min | int | |
| sleep_score | int | 0-100 |
| resting_hr | int | bpm |
| avg_hr | int | bpm |
| hrv_rmssd | float | ms |
| stress_score | int | Garmin |
| body_battery | int | Garmin |
| training_readiness | int | Garmin 0-100 |
| source | str | "garmin" or "manual" |
| raw_data | JSON | full API response |

### NUTRITION_LOG

| Field | Type | Notes |
|---|---|---|
| id | int PK | |
| athlete_id | int FK → ATHLETE | |
| date | date | |
| meal_type | enum | breakfast, lunch, dinner, snack |
| food_name | str | |
| calories | float | kcal |
| protein_g | float | |
| carbs_g | float | |
| fat_g | float | |
| fiber_g | float | |
| sodium_mg | int | |

### HYDRATION_LOG

| Field | Type | Notes |
|---|---|---|
| id | int PK | |
| athlete_id | int FK → ATHLETE | |
| date | date | |
| water_ml | int | total ml consumed |
| source | str | "fatsecret" or "manual" |
| source_id | str | FatSecret food ID |

### TRAINING_PLAN

| Field | Type | Notes |
|---|---|---|
| id | int PK | |
| athlete_id | int FK → ATHLETE | |
| name | str | |
| start_date | date | |
| end_date | date | |
| phase | enum | base, build, peak, race, recovery |
| target_race | str | |
| weekly_volume_km | float | |
| ai_generated | bool | |
| created_at | datetime | |

### WORKOUT

| Field | Type | Notes |
|---|---|---|
| id | int PK | |
| plan_id | int FK → TRAINING_PLAN | |
| date | date | |
| type | enum | easy, tempo, interval, long, recovery |
| title | str | e.g. "Tempo run 8km" |
| description | str | |
| target_hr_zone | int | 1-5 |
| target_pace_min | str | e.g. "5:30" |
| target_distance_km | float | |
| target_duration_min | int | |
| warmup_min | int | |
| cooldown_min | int | |
| intervals_json | JSON | [{reps, work_min, rest_min, target_pace}] |
| status | enum | planned, done, skipped, modified |

### WORKOUT_RESULT

| Field | Type | Notes |
|---|---|---|
| id | int PK | |
| workout_id | int FK → WORKOUT | 1:1 optional |
| actual_distance_km | float | |
| actual_duration_min | int | |
| avg_hr | int | |
| max_hr | int | |
| avg_pace_min | str | |
| avg_cadence | int | |
| elevation_gain_m | int | |
| garmin_activity_id | str | |
| garmin_raw | JSON | full activity data |
| athlete_notes | str | |
| rpe | int | 1-10 |

### AI_ANALYSIS

| Field | Type | Notes |
|---|---|---|
| id | int PK | |
| athlete_id | int FK → ATHLETE | |
| date | date | |
| analysis_type | enum | daily, weekly, post_workout, plan |
| readiness_score | float | 0-100 |
| recovery_status | enum | recovered, compensating, depleted |
| training_load_advice | text | |
| nutrition_advice | text | |
| hydration_advice | text | |
| sleep_advice | text | |
| sources | JSON | [{title, url, relevance}] |
| llm_model | str | |
| prompt_tokens | int | |
| raw_response | text | |
| created_at | datetime | |

### Relationships

- ATHLETE 1:N HEALTH_METRICS
- ATHLETE 1:N NUTRITION_LOG
- ATHLETE 1:N HYDRATION_LOG
- ATHLETE 1:N TRAINING_PLAN
- TRAINING_PLAN 1:N WORKOUT
- WORKOUT 1:0..1 WORKOUT_RESULT
- ATHLETE 1:N AI_ANALYSIS

## AI Engine

### Pipeline (4 steps)

1. **Context Builder**: Gather last 7 days of health_metrics, nutrition_log, completed workouts, current training plan. Format as structured text for LLM prompt.

2. **RAG Search**: Query ChromaDB with context-derived keywords. If fewer than 3 relevant results, perform live PubMed/Semantic Scholar search. Cache new results back to ChromaDB. Return top-5 articles with titles, abstracts, URLs.

3. **LLM Reasoning**: Send system_prompt + athlete_profile + context + RAG results to litellm. Use instructor to enforce Pydantic schema on output. Stream response via SSE for real-time display.

4. **Structured Output**: Validate LLM response against Pydantic schema. Store in SQLite (AI_ANALYSIS table). Display on dashboard.

### Pydantic Schemas

```python
class Source(BaseModel):
    title: str
    url: str
    relevance: str  # why this source is relevant

class DailyAnalysis(BaseModel):
    readiness_score: float          # 0-100
    recovery_status: Literal["recovered", "compensating", "depleted"]
    sleep_assessment: str
    hrv_trend: Literal["improving", "stable", "declining"]
    training_load_advice: str
    nutrition_advice: str
    hydration_ml: int               # recommended ml
    warnings: list[str]             # e.g. "HRV below baseline 3 days"
    sources: list[Source]

class Interval(BaseModel):
    reps: int
    work_min: int
    rest_min: int
    target_pace: str | None = None

class PlannedWorkout(BaseModel):
    day: str                        # "monday"
    type: Literal["easy", "tempo", "interval", "long", "recovery", "rest"]
    title: str                      # "Tempo run 8km"
    description: str
    target_hr_zone: int             # 1-5
    target_pace: str                # "5:30"
    distance_km: float
    duration_min: int
    warmup_min: int = 10
    cooldown_min: int = 10
    intervals: list[Interval] | None = None

class TrainingWeekPlan(BaseModel):
    week_phase: Literal["base", "build", "peak", "race", "recovery"]
    weekly_volume_km: float
    total_sessions: int
    long_run_day: str               # "sunday"
    workouts: list[PlannedWorkout]
    nutrition_strategy: str
    key_focus: str                  # "This week focus on..."
    sources: list[Source]

class PostWorkoutReview(BaseModel):
    overall_rating: Literal["excellent", "good", "adequate", "poor"]
    pace_analysis: str
    hr_analysis: str
    errors: list[str]               # specific mistakes
    improvements: list[str]         # actionable recommendations
    next_workout_advice: str
    sources: list[Source]
```

### System Prompt (core principles)

- Strict but fair running coach for long-distance events.
- Every recommendation backed by athlete data and scientific sources.
- If recovery metrics are low, reduce load — never ignore warning signs.
- Specify HR zone and pace for EVERY workout.
- Analyze errors directly and concretely, no vague phrases.
- Cite sources as [N] Title — URL.
- Do not prescribe load if HRV is below baseline for 3+ consecutive days.
- Always consider periodization phase when planning.

### RAG: Scientific Knowledge Base

**Initial indexing**: Batch query PubMed/Semantic Scholar for ~50-100 articles on key topics:
- HRV-guided training periodization
- Marathon tapering strategies
- Sleep quality and endurance performance
- Carbohydrate periodization for endurance
- Overtraining syndrome markers
- Running economy, cadence, stride optimization

**Query flow**: context → ChromaDB similarity search (k=5) → if < 3 results → live PubMed/Semantic Scholar → cache to ChromaDB → return articles.

## Integrations

### Garmin Connect

- **Library**: `garminconnect` (unofficial, email/password auth)
- **Sync**: Manual button or auto-fetch on startup (last 7 days)
- **Data**: sleep stages, HRV (RMSSD), resting HR, stress score, body battery, training readiness, activity details (pace, HR zones, cadence, elevation)
- **Storage**: raw API response in `raw_data` (JSON), normalized fields in health_metrics columns
- **Deduplication**: upsert on (athlete_id, date)

### FatSecret

- **API**: FatSecret Platform API (OAuth 1.0a for user data, API key for food search)
- **Two modes**: food_search (lookup by name, instant macros) and food_entries (OAuth, import food diary)
- **Data**: calories, protein, carbs, fat, fiber, sodium per food item
- **Hydration**: separate HYDRATION_LOG table tracking daily water intake (ml)

### PubMed / Semantic Scholar

- **PubMed**: biopython (`Bio.Entrez`) — ESearch → EFetch pipeline. Free API key, 10 req/s.
- **Semantic Scholar**: `semanticscholar` library — TLDR summaries, SPECTER embeddings, citation graphs. Free API key, 10 req/s.
- **ChromaDB**: file-based vector store. Stores article embeddings for similarity search. Auto-populated from live queries.

## UI / Dashboard

### Navigation (5 sections)

1. **Dashboard** — readiness score, sleep, HRV, resting HR, today's workout, AI recommendation, week overview
2. **Training** — training plans, workout details, results, post-workout AI reviews
3. **Nutrition** — food log, macro summary, hydration tracker
4. **AI Analysis** — analysis history, detailed recommendations, scientific sources
5. **Sync** — Garmin connection status, FatSecret connection, data import controls

### Dashboard Layout

Top row: 4 metric cards (readiness score 0-100, sleep duration, HRV RMSSD, resting HR) with color-coded status indicators.

Middle row: today's planned workout (with target HR zone, pace, distance) + latest AI recommendation (with warnings and scientific citations).

Bottom row: week overview grid (7 days, color-coded by workout type), weekly volume vs plan, session count.

### UX Patterns

- HTMX partial updates (hx-get, hx-swap) — no page reloads
- SSE (Server-Sent Events) for real-time AI response streaming
- Alpine.js for minimal UI interactivity (modals, dropdowns, toggles)
- Tailwind CSS dark theme by default
- Chart.js for HRV trends, HR zones, weekly volume graphs

## Dependencies

```
[project]
dependencies = [
    # web
    "fastapi>=0.115",
    "uvicorn[standard]>=0.34",
    "jinja2>=3.1",
    "python-multipart>=0.0.18",
    # database
    "sqlalchemy[asyncio]>=2.0",
    "aiosqlite>=0.20",
    "alembic>=1.14",
    # ai / llm
    "litellm>=1.60",
    "instructor>=1.7",
    "chromadb>=0.5",
    # integrations
    "garminconnect>=0.2",
    "httpx>=0.28",
    "biopython>=1.84",
    "semanticscholar>=0.8",
    # data
    "pydantic>=2.10",
    "pydantic-settings>=2.7",
    "pandas>=2.2",
]
```

## Out of Scope

- Multi-user support / authentication system
- Mobile app (responsive web only)
- Billing / subscriptions
- Social features
- Video/guided workouts
- Real-time GPS tracking during workouts
