from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


def hourly_score(pm25, wind, humidity, temperature, rain):
    pollution_score = pm25

    wind_adjustment = min(wind * 1.5, 20)
    humidity_penalty = max(0, humidity - 60) * 0.2
    heat_penalty = max(0, temperature - 30) * 2
    rain_penalty = rain * 20

    return max(
        0,
        pollution_score
        - wind_adjustment
        + humidity_penalty
        + heat_penalty
        + rain_penalty
    )


def find_best_window(hourly, pm25):
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    windows = []

    for i in range(len(hourly["time"]) - 1):
        start = datetime.fromisoformat(
            hourly["time"][i]
        ).replace(tzinfo=now.tzinfo)

        second = datetime.fromisoformat(
            hourly["time"][i + 1]
        ).replace(tzinfo=now.tzinfo)

        end = start + timedelta(hours=2)

        if start < now:
            continue

        if start.hour < 6 or end.hour > 19:
            continue

        if second - start != timedelta(hours=1):
            continue

        scores = []

        for j in (i, i + 1):
            scores.append(
                hourly_score(
                    pm25,
                    hourly["wind_speed_10m"][j],
                    hourly["relative_humidity_2m"][j],
                    hourly["temperature_2m"][j],
                    hourly["precipitation"][j]
                )
            )

        windows.append({
            "start": start.isoformat(),
            "end": end.isoformat(),
            "score": round(sum(scores) / 2, 2),
            "average_wind_kmh": round(
                sum(hourly["wind_speed_10m"][i:i+2]) / 2,
                2
            ),
            "average_temperature": round(
                sum(hourly["temperature_2m"][i:i+2]) / 2,
                2
            )
        })

    if not windows:
        return None

    return min(windows, key=lambda window: window["score"])