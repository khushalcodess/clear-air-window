from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import math


TIMEZONE = ZoneInfo("Asia/Kolkata")
PRACTICE_START_HOUR = 6
PRACTICE_END_HOUR = 19
WINDOW_HOURS = 2


def find_best_window(forecast, now=None):
    now = now or datetime.now(TIMEZONE)
    candidates = []
    readings = {}

    for item in forecast:
        try:
            timestamp = datetime.fromisoformat(
                item["timestamp"]
            )

            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(
                    tzinfo=TIMEZONE
                )

            timestamp = timestamp.astimezone(TIMEZONE)
            pm25 = float(item["pm25"])

            if not math.isfinite(pm25) or pm25 < 0:
                continue

            readings[timestamp] = pm25

        except (KeyError, ValueError, TypeError):
            continue

    for start in sorted(readings):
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
            start + timedelta(hours=i)
            for i in range(WINDOW_HOURS)
        ]

        if not all(hour in readings for hour in hours):
            continue

        values = [readings[hour] for hour in hours]

        average_pm25 = sum(values) / WINDOW_HOURS

        candidates.append({
            "start": start.isoformat(),
            "end": end.isoformat(),
            "average_pm25": round(average_pm25, 1),
            "peak_pm25": round(max(values), 1),
            "score": round(average_pm25, 1)
        })

    if not candidates:
        return None

    return min(
        candidates,
        key=lambda item: (
            item["average_pm25"],
            item["peak_pm25"],
            item["start"]
        )
    )