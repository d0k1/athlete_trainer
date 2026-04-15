# Digital Trainer — AI-тренер по бегу

Персональное веб-приложение для подготовки к марафону и полумарафону. Ежедневный анализ данных с Garmin Connect, импорт питания из FatSecret, генерация тренировочных планов через LLM с научными ссылками.

## Возможности

- **Дашборд** — готовность, сон, HRV, body battery, сегодняшняя тренировка, AI-рекомендация
- **Тренировки** — планы, тренировки с целевыми зонами пульса и темпом, логирование результатов
- **Питание** — дневник с макросами (калории, белки, углеводы, жиры), трекер гидратации
- **AI-анализ** — ежедневный разбор готовности, генерация плана на неделю, разбор тренировки
- **Синхронизация** — импорт данных с Garmin Connect и FatSecret
- **Профиль** — параметры атлета, цели, зоны пульса

## Архитектура

```
Монолит FastAPI (Approach A)
├── FastAPI + Uvicorn (async I/O)
├── SQLAlchemy 2.0 async + aiosqlite → SQLite
├── Alembic (миграции)
├── HTMX + Jinja2 + Tailwind CSS (dark theme)
├── Alpine.js (интерактивность)
├── SSE (Server-Sent Events) для стриминга AI-ответов
├── litellm (мульти-провайдер LLM)
├── ChromaDB (файловая векторная БД для RAG)
├── garminconnect (Garmin Connect API)
└── FatSecret API + Semantic Scholar / PubMed
```

### Структура проекта

```
trainer/
├── app/
│   ├── main.py              # FastAPI app, lifespan, роуты
│   ├── config.py            # Pydantic Settings из .env
│   ├── database.py          # Async-движок и сессия SQLAlchemy
│   ├── models/              # ORM-модели (8 штук)
│   │   ├── athlete.py       # Профиль, параметры, цели
│   │   ├── health.py        # Sleep, HRV, ЧСС покоя, stress, body battery
│   │   ├── nutrition.py     # Meals, macros, hydration
│   │   ├── training.py      # TrainingPlan, Workout, WorkoutResult
│   │   └── analysis.py      # AIAnalysis (recovery, readiness)
│   ├── routes/              # HTMX-эндпойнты
│   │   ├── dashboard.py     # /
│   │   ├── training.py      # /training
│   │   ├── nutrition.py     # /nutrition
│   │   ├── analysis.py      # /analysis (SSE)
│   │   ├── sync.py         # /sync (Garmin, FatSecret)
│   │   └── profile.py      # /profile
│   ├── services/            # Бизнес-логика
│   │   ├── health_analyzer.py  # Readiness score, HRV trend, recovery status
│   │   └── rag.py          # ChromaDB + PubMed + Semantic Scholar
│   ├── integrations/        # Клиенты внешних API
│   │   ├── garmin.py       # Garmin Connect
│   │   └── fatsecret.py    # FatSecret food search
│   ├── ai/                  # LLM и RAG
│   │   ├── schemas.py      # Pydantic-схемы (DailyAnalysis, TrainingWeekPlan...)
│   │   ├── prompts.py      # System prompts, context builders
│   │   └── coach.py        # litellm + SSE streaming
│   └── templates/           # Jinja2 шаблоны
│       ├── base.html        # Базовый layout (HTMX, Alpine, Tailwind)
│       ├── pages/           # Полные страницы
│       └── partials/        # HTMX-фрагменты
├── migrations/              # Alembic
├── static/                  # CSS, JS
└── db.sqlite3              # SQLite (создаётся автоматически)
```

### База данных (8 таблиц)

| Таблица | Описание |
|---|---|
| `athletes` | Профиль атлета, ЧСС, VO2max, цель |
| `health_metrics` | Сон, HRV, ЧСС покоя, стресс, body battery, readiness |
| `nutrition_logs` | Еда, калории, белки, углеводы, жиры |
| `hydration_logs` | Вода (мл) за день |
| `training_plans` | План на период (base/build/peak/race) |
| `workouts` | Отдельная тренировка с зонами и темпом |
| `workout_results` | Фактический результат (дистанция, темп, ЧСС, RPE) |
| `ai_analyses` | AI-разбор (ежедневный, послетренировочный, недельный) |

## Требования

- Python 3.12+
- uv (менеджер пакетов)
- API-ключи (см. `.env.example`)

## Установка и запуск

### 1. Клонирование и зависимости

```bash
cd trainer
uv sync
```

### 2. Настройка переменных окружения

```bash
cp .env.example .env
```

Отредактируйте `.env`:

```bash
# Garmin Connect (для синхронизации health metrics)
GARMIN_EMAIL=your@email.com
GARMIN_PASSWORD=your_password

# FatSecret Platform API
FATSECRET_API_KEY=your_api_key
FATSECRET_SHARED_SECRET=your_shared_secret

# LLM провайдеры (хотя бы один)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# PubMed (бесплатно, требуется email)
NCBI_EMAIL=your@email.com

# Semantic Scholar (бесплатно, опционально)
SEMANTICSCHOLAR_API_KEY=your_key

# База и ChromaDB (по умолчанию уже настроены)
DATABASE_URL=sqlite+aiosqlite:///db.sqlite3
CHROMADB_PATH=./data/chromadb
```

### 3. Миграция базы данных

```bash
uv run alembic upgrade head
```

### 4. Запуск

```bash
uv run uvicorn app.main:app --port 8000 --reload
```

Приложение доступно: http://127.0.0.1:8000

### 5. Первый запуск

1. Откройте http://127.0.0.1:8000/profile — создайте профиль атлета
2. Настройте `/sync` — синхронизируйте Garmin для импорта данных о здоровье
3. На `/nutrition` — начните вести дневник питания
4. На `/training` — добавьте тренировки
5. На `/analysis` — запустите AI-анализ готовности

## Переменные окружения

| Переменная | Обязательно | Описание |
|---|---|---|
| `GARMIN_EMAIL` | Для Garmin sync | Email от Garmin Connect |
| `GARMIN_PASSWORD` | Для Garmin sync | Пароль от Garmin Connect |
| `FATSECRET_API_KEY` | Для FatSecret | API-ключ FatSecret Platform |
| `FATSECRET_SHARED_SECRET` | Для FatSecret | Shared secret FatSecret |
| `OPENAI_API_KEY` | Для AI | Ключ OpenAI (gpt-4o-mini) |
| `ANTHROPIC_API_KEY` | Альтернатива | Ключ Anthropic (claude) |
| `NCBI_EMAIL` | Для PubMed | Email для NCBI Entrez |
| `SEMANTICSCHOLAR_API_KEY` | Опционально | Ключ Semantic Scholar |
| `DATABASE_URL` | По умолчанию | SQLite async connection string |
| `CHROMADB_PATH` | По умолчанию | Путь для хранения ChromaDB |

## Роли LLM-моделей

LLM используется через `litellm`, поэтому можно подставить любого провайдера:

- **OpenAI** — `gpt-4o-mini` (по умолчанию, быстро и дёшево)
- **Anthropic** — `claude-3-haiku` (альтернатива)
- **Ollama** — локальные модели (без API-ключей)

Модель указывается в `app/ai/coach.py` в параметре `model=` каждого вызова.

## RAG — научная база

При первом запросе к AI-анализу происходит:
1. Поиск в локальной ChromaDB (файловая векторная БД)
2. Если результатов < 3 — live-запрос в PubMed и Semantic Scholar
3. Новые статьи кэшируются в ChromaDB

Для предварительной индексации научных статей вызывается `app/services/rag.py` → `initial_indexing()`.

## HTMX-паттерны

- **`hx-get` / `hx-post`** — запросы без перезагрузки страницы
- **`hx-swap`** — куда вставить ответ
- **`hx-target`** — какой элемент обновить
- **SSE (`EventSource`)** — для live-стриминга AI-ответов

## Структура AI-разбора

```
/analysis/daily          GET  SSE-поток — ежедневный анализ готовности
/analysis/weekly/stream  GET  SSE-поток — генерация плана на неделю
/analysis/workout/{id}/stream GET SSE-поток — разбор конкретной тренировки
```

AI отвечает текстом (без структурного JSON), стрим передаётся в браузер через SSE.

## Стек технологий

| Компонент | Технология |
|---|---|
| Backend | FastAPI 0.115+ |
| ORM | SQLAlchemy 2.0 async |
| DB driver | aiosqlite |
| Migrations | Alembic |
| Frontend | HTMX + Jinja2 + Tailwind CSS (dark) |
| Interactivity | Alpine.js |
| LLM | litellm + OpenAI / Anthropic |
| Vector DB | ChromaDB (file-based) |
| Garmin | garminconnect |
| Nutrition | FatSecret Platform API |
| Science search | PubMed (biopython) + Semantic Scholar |
| Package manager | uv |

## Разработка

```bash
# Формат кода (если настроен)
uv run black .

# Тесты (когда будут)
uv run pytest

# Новая миграция после изменения моделей
uv run alembic revision --autogenerate -m "add new field"
uv run alembic upgrade head
```

## Безопасность

- API-ключи хранятся только в `.env` (не коммитится в git)
- SQLAlchemy использует параметризованные запросы (без SQL-инъекций)
- HTMX-запросы валидируются через Pydantic Forms
- LLM-промпты изолированы от внешнего ввода через контекст-билдеры
