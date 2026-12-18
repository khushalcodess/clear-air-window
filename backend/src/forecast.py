import json
import math
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo


AIR_QUALITY_URL = (
    "https://air-quality-api.open-meteo.com/v1/air-quality"
)

TIMEZONE = "Asia/Kolkata"


def get_pm25_forecast(latitude, longitude):
    params = urlencode({
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "pm2_5",
        "timezone": TIMEZONE,
        "forecast_days": 3
    })

    url = f"{AIR_QUALITY_URL}?{params}"

    with urlopen(url, timeout=10) as response:
        data = json.load(response)

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])
    values = hourly.get("pm2_5", [])

    if not times or len(times) != len(values):
        raise ValueError("Invalid PM2.5 forecast response")

    timezone = ZoneInfo(TIMEZONE)
    now = datetime.now(timezone)
    forecast = []

    for timestamp, value in zip(times, values):
        if value is None:
            continue

        pm25 = float(value)

        if not math.isfinite(pm25) or pm25 < 0:
            continue

        forecast_time = datetime.fromisoformat(
            timestamp
        ).replace(tzinfo=timezone)

        if forecast_time < now:
            continue

        forecast.append({
            "timestamp": forecast_time.isoformat(),
            "pm25": round(pm25, 1)
        })

    forecast = forecast[:48]

    if not forecast:
        raise ValueError("No upcoming PM2.5 forecast available")

    return forecast