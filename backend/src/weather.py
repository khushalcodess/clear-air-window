
import json
import math
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo


WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
TIMEZONE = ZoneInfo("Asia/Kolkata")
FOG_CODES = {45, 48}


def get_visibility_status(visibility_m):
    if visibility_m >= 5000:
        return "Good"
    if visibility_m >= 2000:
        return "Moderate"
    if visibility_m >= 1000:
        return "Reduced"
    if visibility_m >= 200:
        return "Poor"
    return "Very Poor"


def get_daylight_map(data):
    daily = data.get("daily") or {}

    dates = daily.get("time") or []
    sunrises = daily.get("sunrise") or []
    sunsets = daily.get("sunset") or []

    daylight = {}

    for date, sunrise, sunset in zip(
        dates, sunrises, sunsets
    ):
        if not sunrise or not sunset:
            continue

        try:
            rise = datetime.fromisoformat(
                sunrise
            ).replace(tzinfo=TIMEZONE)

            setting = datetime.fromisoformat(
                sunset
            ).replace(tzinfo=TIMEZONE)

            if (
                rise.date().isoformat() == date
                and setting.date().isoformat() == date
                and rise < setting
            ):
                daylight[date] = {
                    "sunrise": rise.isoformat(),
                    "sunset": setting.isoformat()
                }

        except (ValueError, TypeError):
            continue

    return daylight


def get_weather_forecast(latitude, longitude):
    params = urlencode({
        "latitude": latitude,
        "longitude": longitude,
        "hourly": (
            "visibility,weather_code,"
            "temperature_2m,wind_speed_10m,"
            "precipitation"
        ),
        "daily": "sunrise,sunset",
        "timezone": "Asia/Kolkata",
        "forecast_days": 3
    })

    url = f"{WEATHER_URL}?{params}"

    with urlopen(url, timeout=10) as response:
        data = json.load(response)

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])
    daylight = get_daylight_map(data)

    fields = [
        "visibility",
        "weather_code",
        "temperature_2m",
        "wind_speed_10m",
        "precipitation"
    ]

    if not times or any(
        len(hourly.get(field, [])) != len(times)
        for field in fields
    ):
        raise ValueError("Invalid weather forecast response")

    now = datetime.now(TIMEZONE)
    forecast = []

    for i, timestamp in enumerate(times):
        forecast_time = datetime.fromisoformat(
            timestamp
        ).replace(tzinfo=TIMEZONE)

        if forecast_time < now:
            continue

        values = [hourly[field][i] for field in fields]

        if any(value is None for value in values):
            continue

        if not all(math.isfinite(float(v)) for v in values):
            continue

        visibility = float(hourly["visibility"][i])
        weather_code = int(hourly["weather_code"][i])
        wind = float(hourly["wind_speed_10m"][i])
        rain = float(hourly["precipitation"][i])

        if min(visibility, wind, rain) < 0:
            continue

        day = daylight.get(
            forecast_time.date().isoformat(), {}
        )

        forecast.append({
            "timestamp": forecast_time.isoformat(),
            "visibility_m": visibility,
            "visibility_km": round(visibility / 1000, 2),
            "visibility_status": get_visibility_status(
                visibility
            ),
            "weather_code": weather_code,
            "fog": weather_code in FOG_CODES,
            "temperature": float(
                hourly["temperature_2m"][i]
            ),
            "wind_kmh": wind,
            "precipitation_mm": rain,
            "sunrise": day.get("sunrise"),
            "sunset": day.get("sunset")
        })

    if not forecast:
        raise ValueError("No upcoming weather forecast available")

    return forecast[:48]
