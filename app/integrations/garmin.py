from datetime import date, datetime
from dataclasses import dataclass
from typing import Optional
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


def get_garmin_client() -> garminconnect.Garmin:
    """Create and return an authenticated Garmin Connect client."""
    if not settings.garmin_email or not settings.garmin_password:
        raise ValueError("Garmin credentials not configured. Set GARMIN_EMAIL and GARMIN_PASSWORD in .env")
    client = garminconnect.Garmin(settings.garmin_email, settings.garmin_password)
    client.login()
    return client


def parse_duration_to_minutes(duration: int | str | None) -> int:
    """Parse a duration value to minutes. Handles HH:MM:SS strings and integer minutes."""
    if duration is None:
        return 0
    if isinstance(duration, int):
        return duration
    if isinstance(duration, str):
        parts = duration.split(":")
        if len(parts) == 3:
            return int(parts[0]) * 60 + int(parts[1])
        elif len(parts) == 2:
            return int(parts[0])
    return 0


def fetch_health_metrics(client: garminconnect.Garmin, target_date: date) -> Optional[GarminHealthData]:
    """Fetch and normalize health metrics for a single date from Garmin Connect."""
    date_str = target_date.isoformat()

    try:
        sleep = client.get_sleep_data(date_str)
    except Exception:
        sleep = {}

    try:
        hrv_data = client.get_hrv_data(date_str)
    except Exception:
        hrv_data = {}

    try:
        body_comp = client.get_body_composition(date_str)
    except Exception:
        body_comp = {}

    try:
        training_readiness = client.get_training_readiness(date_str)
    except Exception:
        training_readiness = {}

    # Parse sleep duration
    daily_sleep = sleep.get("dailySleepDuration", 0)
    total_sleep = parse_duration_to_minutes(daily_sleep)

    # Deep, REM, light sleep in minutes
    deep_sleep = sleep.get("deepSleepDuration", 0)
    rem_sleep = sleep.get("remSleepDuration", 0)
    light_sleep = sleep.get("lightSleepDuration", 0)

    if isinstance(deep_sleep, str):
        deep_sleep = parse_duration_to_minutes(deep_sleep)
    if isinstance(rem_sleep, str):
        rem_sleep = parse_duration_to_minutes(rem_sleep)
    if isinstance(light_sleep, str):
        light_sleep = parse_duration_to_minutes(light_sleep)

    # HRV RMSSD
    hrv_summary = hrv_data.get("hrvSummary", {})
    hrv_rmssd = hrv_summary.get("rmssd", 0.0) or 0.0

    # Resting HR from body composition
    resting_hr = body_comp.get("restingHeartRate", 0) or 0

    # Stress and body battery
    stress_score = body_comp.get("averageStressLevel", 0) or 0
    body_battery_charged = body_comp.get("bodyBatteryCharged", 0) or 0
    body_battery_drained = body_comp.get("bodyBatteryDrained", 0) or 0
    body_battery = max(body_battery_charged, 0)  # Use charged level

    # Training readiness score
    training_readiness_score = training_readiness.get("trainingReadinessScore", 0) or 0

    # Sleep score
    sleep_score = sleep.get("sleepScore", 0) or 0

    return GarminHealthData(
        date=target_date,
        total_sleep_min=total_sleep,
        deep_sleep_min=deep_sleep,
        rem_sleep_min=rem_sleep,
        light_sleep_min=light_sleep,
        sleep_score=sleep_score,
        resting_hr=resting_hr,
        avg_hr=0,  # Not available from daily metrics
        hrv_rmssd=float(hrv_rmssd),
        stress_score=stress_score,
        body_battery=body_battery,
        training_readiness=training_readiness_score,
        raw_data={"sleep": sleep, "hrv": hrv_data, "body_composition": body_comp},
    )


def fetch_recent_activities(client: garminconnect.Garmin, days: int = 7) -> list[dict]:
    """Fetch recent activities from Garmin Connect."""
    activities = client.get_activities(0, days)
    return activities or []


def normalize_activity(activity: dict) -> dict:
    """Normalize a Garmin activity dict to a consistent format."""
    return {
        "garmin_activity_id": str(activity.get("activityId", "")),
        "activity_type": activity.get("activityType", {}).get("typeKey", "unknown"),
        "title": activity.get("activityName", "Unknown Activity"),
        "date": activity.get("startTimeLocal", "")[:10] if activity.get("startTimeLocal") else None,
        "distance_km": (activity.get("distanceInMeters", 0) or 0) / 1000,
        "duration_min": (activity.get("durationInSeconds", 0) or 0) / 60,
        "avg_hr": activity.get("averageHR", 0) or 0,
        "max_hr": activity.get("maxHR", 0) or 0,
        "avg_pace_min": activity.get("averageSpeed", 0),
        "avg_cadence": activity.get("averageCadence", 0) or 0,
        "elevation_gain_m": activity.get("elevationGain", 0) or 0,
        "garmin_raw": activity,
    }
