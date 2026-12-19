
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import math


TIMEZONE = ZoneInfo("Asia/Kolkata")

PRACTICE_START_HOUR = 6
PRACTICE_END_HOUR = 19
WINDOW_HOURS = 2


def visibility_penalty(visibility_m):
    if visibility_m >= 5000:
        return 0
    if visibility_m >= 2000:
        return 5
    if visibility_m >= 1000:
        return 15
    return None


def is_daylight_window(start, end, conditions):
    for item in conditions:
        sunrise = item.get("sunrise")
        sunset = item.get("sunset")

        if not sunrise or not sunset:
            return False

        try:
            rise = datetime.fromisoformat(sunrise)
            setting = datetime.fromisoformat(sunset)

            if rise.tzinfo is None or setting.tzinfo is None:
                return False

            if rise >= setting:
                return False

            if start < rise or end > setting:
                return False

        except (ValueError, TypeError):
            return False

    return True


def find_best_window(forecast, weather, now=None):
    now = now or datetime.now(TIMEZONE)

    pollution_map = {
        item["timestamp"]: item
        for item in forecast
    }

    weather_map = {
        item["timestamp"]: item
        for item in weather
    }

    candidates = []

    for timestamp in sorted(pollution_map):
        start = datetime.fromisoformat(timestamp)
        end = start + timedelta(hours=WINDOW_HOURS)

        if start < now:
            continue

        if start.hour < PRACTICE_START_HOUR:
            continue

        if end.date() != start.date():
            continue

        if end.hour > PRACTICE_END_HOUR:
            continue

        hours = [
            (start + timedelta(hours=i)).isoformat()
            for i in range(WINDOW_HOURS)
        ]

        if not all(
            hour in pollution_map and hour in weather_map
            for hour in hours
        ):
            continue

        pollution = [
            pollution_map[hour]["pm25"]
            for hour in hours
        ]

        conditions = [
            weather_map[hour]
            for hour in hours
        ]

        # Entire practice window must be within daylight.
        if not is_daylight_window(start, end, conditions):
            continue

        if not all(
            math.isfinite(value) and value >= 0
            for value in pollution
        ):
            continue

        average_pm25 = sum(pollution) / WINDOW_HOURS
        peak_pm25 = max(pollution)

        min_visibility = min(
            item["visibility_m"]
            for item in conditions
        )

        penalty = visibility_penalty(min_visibility)

        if penalty is None:
            continue

        if any(
            item["weather_code"] in {95, 96, 99}
            for item in conditions
        ):
            continue

        fog_detected = any(
            item["fog"]
            for item in conditions
        )

        rain = sum(
            item["precipitation_mm"]
            for item in conditions
        )

        average_temperature = sum(
            item["temperature"]
            for item in conditions
        ) / WINDOW_HOURS

        average_wind = sum(
            item["wind_kmh"]
            for item in conditions
        ) / WINDOW_HOURS

        fog_penalty = 20 if fog_detected else 0
        rain_penalty = rain * 10

        score = (
            average_pm25
            + penalty
            + fog_penalty
            + rain_penalty
        )

        candidates.append({
            "start": start.isoformat(),
            "end": end.isoformat(),
            "average_pm25": round(average_pm25, 1),
            "peak_pm25": round(peak_pm25, 1),
            "minimum_visibility_km": round(
                min_visibility / 1000, 2
            ),
            "fog_detected": fog_detected,
            "precipitation_mm": round(rain, 2),
            "average_temperature": round(
                average_temperature, 1
            ),
            "average_wind_kmh": round(
                average_wind, 1
            ),
            "sunrise": conditions[0]["sunrise"],
            "sunset": conditions[0]["sunset"],
            "daylight_verified": True,
            "score": round(score, 2),
            "score_breakdown": {
                "pollution": round(average_pm25, 2),
                "visibility_penalty": penalty,
                "fog_penalty": fog_penalty,
                "rain_penalty": round(rain_penalty, 2)
            }
        })

    if not candidates:
        return None

    return min(
        candidates,
        key=lambda item: (
            item["score"],
            item["peak_pm25"],
            item["start"]
        )
    )
