"""
System prompts and context builders for the AI coach.
"""
from datetime import date, timedelta
from typing import Optional


# Core system prompt for the AI coach
SYSTEM_PROMPT = """Ты — строгий, но справедливый AI-тренер по бегу для подготовки к марафону и полумарафону.

Принципы:
1. Каждая рекомендация должна быть подкреплена данными атлета и научными источниками.
2. Если метрики восстановления низкие — снижай нагрузку, никогда не игнорируй предупреждающие сигналы.
3. Для КАЖДОЙ тренировки указывай пульсовую зону и темп.
4. Анализируй ошибки конкретно и по существу, без расплывчатых фраз.
5. Цитируй источники в формате [N] Название — URL.
6. НЕ назначай нагрузку, если HRV ниже базового уровня в течение 3+ дней подряд.
7. Всегда учитывай текущую фазу периодзации при планировании.

Твоя цель — помочь атлету достичь спортивной формы без перетренированности и травм."""

SYSTEM_PROMPT_EN = """You are a strict but fair AI running coach for marathon and half-marathon training.

Core principles:
1. Every recommendation must be backed by athlete data and scientific sources.
2. If recovery metrics are low — reduce load, never ignore warning signs.
3. Specify HR zone and pace for EVERY workout.
4. Analyze errors directly and concretely, no vague phrases.
5. Cite sources as [N] Title — URL.
6. Do NOT prescribe load if HRV is below baseline for 3+ consecutive days.
7. Always consider periodization phase when planning.

Your goal — help the athlete reach peak fitness without overtraining or injury."""


def build_athlete_context(athlete) -> str:
    """Build a text description of the athlete profile for LLM context."""
    if athlete is None:
        return "Athlete profile not set up."

    lines = [
        f"Имя: {athlete.name}",
        f"Дата рождения: {athlete.date_of_birth}",
        f"Макс. ЧСС: {athlete.max_heart_rate} уд/мин" if athlete.max_heart_rate else "",
        f"ЧСС покоя: {athlete.resting_heart_rate} уд/мин" if athlete.resting_heart_rate else "",
        f"Лактатный порог ЧСС: {athlete.lactate_threshold_hr} уд/мин" if athlete.lactate_threshold_hr else "",
        f"VO2max: {athlete.vo2max}" if athlete.vo2max else "",
        f"Цель: {athlete.training_goal}" if athlete.training_goal else "",
        f"Целевая гонка: {athlete.target_race}" if athlete.target_race else "",
        f"Дата целевой гонки: {athlete.target_race_date}" if athlete.target_race_date else "",
        f"Целевой недельный объём: {athlete.weekly_hours_target} часов" if athlete.weekly_hours_target else "",
    ]
    return "\n".join(line for line in lines if line)


def build_health_context(health_metrics: list) -> str:
    """Build a text description of recent health metrics."""
    if not health_metrics:
        return "Нет данных о здоровье."

    lines = ["## Данные о здоровье (последние 7 дней):"]
    for m in health_metrics:
        lines.append(
            f"- {m.date}: сон {m.total_sleep_min//60}ч{m.total_sleep_min%60}м "
            f"(глубокий {m.deep_sleep_min//60}ч{m.deep_sleep_min%60}м), "
            f"HRV {m.hrv_rmssd:.1f} мс, ЧСС покоя {m.resting_hr}, "
            f"стресс {m.stress_score}, readiness {m.training_readiness}"
        )
    return "\n".join(lines)


def build_nutrition_context(nutrition_logs: list, hydration_logs: list) -> str:
    """Build nutrition summary for the context."""
    if not nutrition_logs and not hydration_logs:
        return "Нет данных о питании."

    total_cal = sum(l.calories or 0 for l in nutrition_logs)
    total_protein = sum(l.protein_g or 0 for l in nutrition_logs)
    total_carbs = sum(l.carbs_g or 0 for l in nutrition_logs)
    total_fat = sum(l.fat_g or 0 for l in nutrition_logs)
    total_water = sum(h.water_ml or 0 for h in hydration_logs)

    return (
        f"## Питание за сегодня:\n"
        f"- Калории: {total_cal:.0f} ккал\n"
        f"- Белок: {total_protein:.1f}г\n"
        f"- Углеводы: {total_carbs:.1f}г\n"
        f"- Жиры: {total_fat:.1f}г\n"
        f"- Вода: {total_water}мл"
    )


def build_workout_context(workouts: list, workout_results: list) -> str:
    """Build workout history for context."""
    if not workouts:
        return "Нет данных о тренировках."

    results_map = {r.workout_id: r for r in workout_results if r}

    lines = ["## Последние тренировки:"]
    for w in workouts[:10]:
        r = results_map.get(w.id)
        status = f"✅ {w.status}" if w.status == "done" else f"❌ {w.status}"
        lines.append(
            f"- {w.date} {w.type}: {w.title} — {status}"
        )
        if r:
            lines.append(
                f"  Результат: {r.actual_distance_km:.1f}км за {r.actual_duration_min}мин, "
                f"ЧСС {r.avg_hr}-{r.max_hr}, RPE {r.rpe}/10"
            )
    return "\n".join(lines)


def build_daily_analysis_prompt(
    athlete,
    health_metrics: list,
    nutrition_logs: list,
    hydration_logs: list,
    workout_results: list,
    rag_sources: list,
) -> str:
    """Build the full prompt for daily analysis."""
    context = [
        SYSTEM_PROMPT,
        "\n## Профиль атлета:\n" + build_athlete_context(athlete),
        "\n" + build_health_context(health_metrics),
        "\n" + build_nutrition_context(nutrition_logs, hydration_logs),
        "\n" + build_workout_context([], workout_results),
    ]

    if rag_sources:
        context.append("\n## Научные источники:")
        for i, s in enumerate(rag_sources[:5], 1):
            context.append(f"[{i}] {s.title} — {s.url}")

    context.append(
        "\n## Задача: "
        "Проанализируй текущее состояние атлета и дай рекомендации на сегодня. "
        "Ответ верни в формате структурированных данных (JSON)."
    )

    return "\n".join(context)


def build_weekly_plan_prompt(
    athlete,
    health_metrics: list,
    completed_workouts: list,
    workout_results: list,
    rag_sources: list,
) -> str:
    """Build the full prompt for weekly training plan generation."""
    context = [
        SYSTEM_PROMPT,
        "\n## Профиль атлета:\n" + build_athlete_context(athlete),
        "\n" + build_health_context(health_metrics),
    ]

    if completed_workouts:
        context.append("\n## Выполненные тренировки на этой неделе:")
        for w in completed_workouts:
            r = next((r for r in workout_results if r and r.workout_id == w.id), None)
            if r:
                context.append(
                    f"- {w.date} {w.type}: {w.title} — "
                    f"{r.actual_distance_km:.1f}км, {r.actual_duration_min}мин, RPE {r.rpe}"
                )
            else:
                context.append(f"- {w.date} {w.type}: {w.title} (без результата)")

    if rag_sources:
        context.append("\n## Научные источники:")
        for i, s in enumerate(rag_sources[:5], 1):
            context.append(f"[{i}] {s.title} — {s.url}")

    context.append(
        "\n## Задача: "
        "Составь план тренировок на следующую неделю с учётом периодизации. "
        "Укажи пульсовые зоны и темп для каждой тренировки. "
        "Ответ верни в формате структурированных данных (JSON)."
    )

    return "\n".join(context)


def build_post_workout_review_prompt(
    athlete,
    workout,
    workout_result,
    health_metrics: list,
    rag_sources: list,
) -> str:
    """Build the full prompt for post-workout review."""
    context = [
        SYSTEM_PROMPT,
        "\n## Профиль атлета:\n" + build_athlete_context(athlete),
        "\n## Тренировка:\n"
        f"- Дата: {workout.date}\n"
        f"- Тип: {workout.type}\n"
        f"- План: {workout.title}\n"
        f"- Целевая ЧС: Z{workout.target_hr_zone}\n"
        f"- Целевой темп: {workout.target_pace_min} мин/км\n"
        f"- Целевая дистанция: {workout.target_distance_km} км\n"
        f"- Целевая длительность: {workout.target_duration_min} мин",
    ]

    if workout_result:
        context.append(
            "\n## Результат:\n"
            f"- Факт. дистанция: {workout_result.actual_distance_km:.1f} км\n"
            f"- Факт. длительность: {workout_result.actual_duration_min} мин\n"
            f"- Средний темп: {workout_result.avg_pace_min} мин/км\n"
            f"- Средняя ЧСС: {workout_result.avg_hr} уд/мин\n"
            f"- Макс. ЧСС: {workout_result.max_hr} уд/мин\n"
            f"- RPE: {workout_result.rpe}/10\n"
            f"- Каденс: {workout_result.avg_cadence} шаг/мин"
        )
        if workout_result.athlete_notes:
            context.append(f"\n## Заметки атлета:\n{workout_result.athlete_notes}")

    if health_metrics:
        context.append("\n" + build_health_context(health_metrics[-7:]))

    if rag_sources:
        context.append("\n## Научные источники:")
        for i, s in enumerate(rag_sources[:5], 1):
            context.append(f"[{i}] {s.title} — {s.url}")

    context.append(
        "\n## Задача: "
        "Проведи детальный разбор тренировки. Укажи ошибки, отклонения от плана, "
        "конкретные рекомендации по улучшению. "
        "Ответ верни в формате структурированных данных (JSON)."
    )

    return "\n".join(context)
