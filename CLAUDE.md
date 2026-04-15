# CLAUDE.md — Digital Trainer

## О проекте

Персональный AI-тренер по бегу. FastAPI монолит, async SQLAlchemy + SQLite, HTMX + Jinja2. LLM-анализ через litellm + SSE.

## Быстрый старт

```bash
cd /Users/dkirpichenkov/source/trainer
cp .env.example .env
# заполнить .env ключами
uv run alembic upgrade head
uv run uvicorn app.main:app --port 8000
```

## Архитектура

```
Монолит FastAPI (single process, async I/O)
├── app/
│   ├── main.py              — app = FastAPI(), lifespan, include_routers
│   ├── config.py            — Settings (pydantic-settings)
│   ├── database.py          — async_engine, async_sessionmaker, get_db
│   ├── models/              — SQLAlchemy ORM модели (8 штук)
│   ├── routes/             — APIRouter-ы (6 штук)
│   ├── services/            — Бизнес-логика (health_analyzer, rag)
│   ├── integrations/        — Внешние API (garmin, fatsecret)
│   ├── ai/                 — LLM (schemas, prompts, coach)
│   └── templates/           — Jinja2 шаблоны
├── migrations/              — Alembic
├── db.sqlite3             — SQLite (aiosqlite)
└── data/chromadb/         — ChromaDB files
```

## Важные соглашения

### Именование файлов моделей
- `app/models/__init__.py` — импортирует и реэкспортирует все модели. **Всегда добавлять новую модель сюда.**
- Модели лежат в `app/models/` по домену (athlete.py, health.py, training.py, etc.)

### Регистрация роутов
1. Роут создаётся в `app/routes/<name>.py` — `router = APIRouter()`
2. Импортируется в `app/routes/__init__.py` — `from app.routes.<name> import router as <name>_router`
3. Подключается в `app/main.py` — `app.include_router(<name>_router)`

**Нельзя** подключать роуты напрямую в `main.py` без регистрации в `__init__.py`.

### Alembic и модели
- Миграции генерируются: `uv run alembic revision --autogenerate -m "description"`
- **Всегда проверять** что `env.py` импортирует новые модели в `from app.models import *`
- Перед генерацией миграции: `cd trainer` (корень проекта)

### База данных
- **Только async** — `aiosqlite`, `async_sessionmaker`, `AsyncSession`
- **Никакого sync SQLAlchemy** — это нарушит работу Uvicorn
- Upsert: проверять `existing`, обновлять или создавать новый

### LLM и SSE
- litellm использует `stream=True` для SSE
- SSE-формат: `data: {json.dumps({'token': content})}\n\n`
- Завершение: `data: {"done": true}\n\n`
- Ошибка: `data: {"error": "message"}\n\n`

### HTMX
- `hx-get` / `hx-post` — без перезагрузки страницы
- `hx-swap="none"` — ответ не вставляется в DOM (нужно обрабатывать вручную JS)
- `hx-target` — id элемента для обновления
- Для live-поиска: `hx-trigger="keyup changed delay:300ms"`

### Jinja2 шаблоны
- `app/templates/base.html` — базовый layout (nav, Tailwind, HTMX, Alpine)
- `app/templates/pages/` — полные страницы (наследуют base)
- `app/templates/partials/` — HTMX-фрагменты для async-загрузки
- Все страницы наследуют `{% extends "base.html" %}`

## Структура базы (8 таблиц)

```
athletes
  └── health_metrics (1:N)
  └── nutrition_logs (1:N)
  └── hydration_logs (1:N)
  └── training_plans (1:N)
        └── workouts (1:N)
              └── workout_results (1:0..1)
  └── ai_analyses (1:N)
```

## Enums (важно для API)

```python
# athlete.py
TrainingGoal: general_fitness, half_marathon, marathon, km5, km10

# training.py
WorkoutType: easy, tempo, interval, long, recovery, rest
PlanPhase: base, build, peak, race, recovery
WorkoutStatus: planned, done, skipped, modified

# analysis.py
AnalysisType: daily, weekly, post_workout, plan
RecoveryStatus: recovered, compensating, depleted
```

## API-эндпойнты

| Роут | Метод | Описание |
|---|---|---|
| `/` | GET | Дашборд |
| `/profile` | GET/POST | Профиль атлета |
| `/training` | GET | Тренировки и планы |
| `/api/training/workout` | POST | Создать тренировку |
| `/api/training/workout/{id}/complete` | POST | Завершить тренировку |
| `/api/training/plan` | POST | Создать план |
| `/nutrition` | GET | Питание и гидратация |
| `/api/nutrition/search` | GET | Поиск еды (FatSecret) |
| `/api/nutrition/log` | POST | Добавить запись питания |
| `/api/nutrition/hydration` | POST | Добавить воду |
| `/sync` | GET | Страница синхронизации |
| `/sync/garmin` | POST | Синхронизировать Garmin |
| `/analysis` | GET | AI-анализ |
| `/analysis/daily` | GET | SSE — ежедневный анализ |
| `/analysis/weekly/stream` | GET | SSE — план на неделю |
| `/analysis/workout/{id}/stream` | GET | SSE — разбор тренировки |

## Git workflow

1. Файлы создаются в `app/` subagent-ом или вручную
2. `git add <files>` → `git commit -m "feat: description"`
3. **Сообщения коммитов** — только на английском, префикс `feat:` / `fix:` / `docs:`
4. **Никаких merge-коммитов** в этой ветке

## Типичные ошибки

### "aiosqlite is not async"
**Причина:** В `migrations/env.py` использовался `database_url.replace("+aiosqlite", "")`.
**Фикс:** Убрать `.replace()`, оставить `sqlite+aiosqlite:///db.sqlite3`.

### "pysqlite is not async"
**Причина:** Alembic пытался создать sync engine.
**Фикс:** `env.py` должен использовать `async_engine_from_config` из `sqlalchemy.ext.asyncio`.

### "The asyncio extension requires an async driver"
**Причина:** Несовпадение строки подключения — драйвер не async.
**Фикс:** Проверить что `DATABASE_URL` начинается с `sqlite+aiosqlite://`.

### Import cycle в routes
**Причина:** `app/routes/__init__.py` импортирует из `main.py` или наоборот.
**Фикс:** Все импорты моделей идут через `app.models`, роуты импортятся в `__init__.py`, а он импортится в `main.py`.

### litellm SyntaxError
**Причина:** Был `await instructor acompletion(...)` — неправильный синтаксис.
**Фикс:** Использовать только `await litellm.acompletion(...)` с `stream=True`.

## ChromaDB

- Хранится в `./data/chromadb/`
- Коллекция: `scientific_articles`
- Схема: `id=pmid, document=abstract, metadata={title, url, journal, year}`
- Поиск: `collection.query(query_texts=[...], n_results=5)`

## RAG-пайплайн

```
Запрос → ChromaDB similarity search (k=5)
       → если <3 результатов → PubMed + Semantic Scholar live
       → кэшировать новые статьи в ChromaDB
       → вернуть top-5
```

## Правила для subagent-ов

1. **Всегда** запускать `uv sync` после добавления зависимости
2. **Всегда** запускать `uv run alembic revision --autogenerate` после изменения моделей
3. **Всегда** проверять что `env.py` импортирует новые модели
4. **Никогда** не коммитить `.env` или `db.sqlite3`
5. **Всегда** использовать `aiosqlite` ( НЕ `sqlite3` напрямую)

## FastAPI Lifespan

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)  # создаёт таблицы
    yield
    # cleanup если нужен
```

Lifespan создаёт таблицы через `create_all` (не через Alembic) при старте. Для миграций Alembic запускается отдельно.

## Environment

```
.env                        — секретные ключи (НЕ коммитится)
.env.example               — пример (коммитится)
db.sqlite3                 — локальная БД (НЕ коммитится)
data/chromadb/            — векторная БД (НЕ коммитится)
static/                   — статика (коммитится)
```
