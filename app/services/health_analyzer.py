"""
Health analysis service — recovery and readiness calculations.
"""
from datetime import date, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import HealthMetrics


def calculate_readiness_score(
    hrv_rmssd: float,
    resting_hr: int,
    sleep_score: int,
    stress_score: int,
    body_battery: int,
    training_readiness: Optional[int] = None,
) -> float:
    """
    Calculate a composite readiness score (0-100) from available metrics.
    Uses Garmin's training_readiness if available, otherwise computes an estimate.
    """
    if training_readiness is not None:
        return float(training_readiness)

    # Normalize HRV to 0-100 (typical range 20-100 ms RMSSD)
    hrv_score = min(100, max(0, (hrv_rmssd - 20) / 80 * 100))

    # Resting HR score (lower is better, typical range 40-90)
    if resting_hr <= 50:
        hr_score = 100
    elif resting_hr >= 90:
        hr_score = 0
    else:
        hr_score = 100 - (resting_hr - 50) * (100 / 40)

    # Sleep score directly 0-100
    sleep_score_norm = sleep_score if sleep_score else 50

    # Stress inverse (lower is better, typical range 0-100)
    stress_score_norm = stress_score if stress_score else 50
    stress_score_norm = 100 - stress_score_norm

    # Body battery directly 0-100
    body_battery_score = body_battery if body_battery else 50

    # Weighted average
    score = (
        hrv_score * 0.30 +
        hr_score * 0.20 +
        sleep_score_norm * 0.25 +
        stress_score_norm * 0.10 +
        body_battery_score * 0.15
    )
    return round(score, 1)


def determine_recovery_status(
    hrv_rmssd: float,
    hrv_baseline: float,
    recovery_nights: int,
) -> str:
    """
    Determine recovery status based on HRV trend.
    Returns: 'recovered', 'compensating', or 'depleted'
    """
    if hrv_rmssd >= hrv_baseline * 0.95:
        return "recovered"
    elif hrv_rmssd >= hrv_baseline * 0.80:
        return "compensating"
    else:
        return "depleted"


def calculate_hrv_baseline(health_metrics: list[HealthMetrics]) -> float:
    """
    Calculate HRV baseline from the last 14 days of data.
    Uses rolling average of last 7 days where HRV was measured.
    """
    if not health_metrics:
        return 50.0  # Default baseline

    hrv_values = [m.hrv_rmssd for m in health_metrics if m.hrv_rmssd and m.hrv_rmssd > 0]
    if not hrv_values:
        return 50.0

    # Use last 7 values or available values
    recent = hrv_values[:7] if len(hrv_values) >= 7 else hrv_values
    return sum(recent) / len(recent)


def get_hrv_trend(health_metrics: list[HealthMetrics]) -> str:
    """
    Determine HRV trend over the past 7 days.
    Returns: 'improving', 'stable', or 'declining'
    """
    if len(health_metrics) < 4:
        return "stable"

    # Sort by date descending
    sorted_metrics = sorted(health_metrics, key=lambda m: m.date, reverse=True)
    recent = sorted_metrics[:7]

    hrv_values = [m.hrv_rmssd for m in recent if m.hrv_rmssd and m.hrv_rmssd > 0]
    if len(hrv_values) < 3:
        return "stable"

    first_half = hrv_values[len(hrv_values)//2:]
    second_half = hrv_values[:len(hrv_values)//2]

    avg_first = sum(first_half) / len(first_half)
    avg_second = sum(second_half) / len(second_half)

    pct_change = (avg_second - avg_first) / avg_first * 100

    if pct_change > 5:
        return "improving"
    elif pct_change < -5:
        return "declining"
    else:
        return "stable"


async def get_recovery_summary(
    db: AsyncSession,
    athlete_id: int,
    days: int = 7,
) -> dict:
    """
    Get a comprehensive recovery summary for an athlete over the past N days.
    """
    today = date.today()
    start_date = today - timedelta(days=days)

    result = await db.execute(
        select(HealthMetrics)
        .where(HealthMetrics.athlete_id == athlete_id)
        .where(HealthMetrics.date >= start_date)
        .where(HealthMetrics.date <= today)
        .order_by(HealthMetrics.date.desc())
    )
    metrics = list(result.scalars().all())

    if not metrics:
        return {
            "readiness_score": 0,
            "recovery_status": "depleted",
            "hrv_trend": "stable",
            "avg_sleep_hours": 0,
            "avg_hrv": 0,
            "avg_resting_hr": 0,
            "avg_stress": 0,
            "avg_body_battery": 0,
            "days_below_baseline": 0,
            "warnings": [],
        }

    hrv_baseline = calculate_hrv_baseline(metrics)

    latest = metrics[0]
    readiness = calculate_readiness_score(
        hrv_rmssd=latest.hrv_rmssd or 0,
        resting_hr=latest.resting_hr or 60,
        sleep_score=latest.sleep_score or 50,
        stress_score=latest.stress_score or 50,
        body_battery=latest.body_battery or 50,
        training_readiness=latest.training_readiness,
    )

    hrv_trend = get_hrv_trend(metrics)
    recovery_status = determine_recovery_status(
        hrv_rmssd=latest.hrv_rmssd or 0,
        hrv_baseline=hrv_baseline,
        recovery_nights=days,
    )

    # Calculate averages
    n = len(metrics)
    avg_hrv = sum(m.hrv_rmssd or 0 for m in metrics) / n
    avg_resting_hr = sum(m.resting_hr or 0 for m in metrics) / n
    avg_stress = sum(m.stress_score or 0 for m in metrics) / n
    avg_body_battery = sum(m.body_battery or 0 for m in metrics) / n
    avg_sleep_hours = sum(m.total_sleep_min or 0 for m in metrics) / n / 60

    # Count days below baseline
    days_below = sum(1 for m in metrics if m.hrv_rmssd and m.hrv_rmssd < hrv_baseline * 0.85)

    # Generate warnings
    warnings = []
    if days_below >= 3:
        warnings.append(f"HRV ниже базового уровня {days_below} из {n} дней")
    if latest.stress_score and latest.stress_score > 70:
        warnings.append(f"Высокий уровень стресса: {latest.stress_score}")
    if latest.body_battery and latest.body_battery < 30:
        warnings.append(f"Низкая body battery: {latest.body_battery}")
    if avg_sleep_hours < 7:
        warnings.append(f"Недостаточный сон: {avg_sleep_hours:.1f}ч в среднем")
    if readiness < 50:
        warnings.append(f"Низкая готовность: {readiness}/100")

    return {
        "readiness_score": readiness,
        "recovery_status": recovery_status,
        "hrv_trend": hrv_trend,
        "avg_sleep_hours": round(avg_sleep_hours, 1),
        "avg_hrv": round(avg_hrv, 1),
        "avg_resting_hr": round(avg_resting_hr, 1),
        "avg_stress": round(avg_stress, 1),
        "avg_body_battery": round(avg_body_battery, 1),
        "days_below_baseline": days_below,
        "warnings": warnings,
    }
