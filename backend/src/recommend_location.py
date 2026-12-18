import json
import math
import logging

from concurrent.futures import ThreadPoolExecutor

from forecast import get_pm25_forecast
from weather import get_weather_forecast
from scoring import find_best_window


logger = logging.getLogger(__name__)


def response(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(body, allow_nan=False)
    }


def validate_coordinates(latitude, longitude):
    if not (
        math.isfinite(latitude)
        and math.isfinite(longitude)
    ):
        raise ValueError("Invalid coordinates")

    if not (
        6 <= latitude <= 38
        and 68 <= longitude <= 98
    ):
        raise ValueError(
            "Coordinates outside supported region"
        )


def merge_forecasts(pollution, weather):
    weather_by_time = {
        item["timestamp"]: item
        for item in weather
    }

    return [
        {
            **item,
            **weather_by_time.get(
                item["timestamp"], {}
            )
        }
        for item in pollution
    ]


def build_explanation(window):
    if not window:
        return [
            "No suitable two-hour window was found "
            "within the available forecast."
        ]

    return [
        (
            "Predicted average PM2.5: "
            f"{window['average_pm25']} ug/m3."
        ),
        (
            "Predicted peak PM2.5: "
            f"{window['peak_pm25']} ug/m3."
        ),
        (
            "Minimum predicted visibility: "
            f"{window['minimum_visibility_km']} km."
        ),
        (
            "Average temperature: "
            f"{window['average_temperature']} C."
        ),
        (
            "Average wind speed: "
            f"{window['average_wind_kmh']} km/h."
        ),
        (
            "Fog predicted."
            if window["fog_detected"]
            else "No fog predicted during this window."
        ),
        (
            "Expected precipitation: "
            f"{window['precipitation_mm']} mm."
        ),
        (
            "This window has the lowest combined "
            "pollution and weather score among "
            "eligible forecast windows."
        ),
        (
            "No local station measurements have "
            "been linked to this location."
        )
    ]


def handler(event, context):
    try:
        params = event.get(
            "queryStringParameters"
        ) or {}

        try:
            latitude = float(params.get("lat", ""))
            longitude = float(params.get("lon", ""))

            validate_coordinates(
                latitude, longitude
            )

        except (ValueError, TypeError):
            return response(400, {
                "ok": False,
                "error": (
                    "Valid coordinates within the "
                    "supported region are required."
                )
            })

        name = (
            params.get("name")
            or "Selected location"
        ).strip()[:150]

        pollution = []
        weather = []
        warnings = []

        with ThreadPoolExecutor(
            max_workers=2
        ) as executor:

            pollution_future = executor.submit(
                get_pm25_forecast,
                latitude,
                longitude
            )

            weather_future = executor.submit(
                get_weather_forecast,
                latitude,
                longitude
            )

            try:
                pollution = pollution_future.result()

            except Exception:
                logger.exception(
                    "Pollution forecast unavailable"
                )
                warnings.append(
                    "Pollution forecast unavailable."
                )

            try:
                weather = weather_future.result()

            except Exception:
                logger.exception(
                    "Weather forecast unavailable"
                )
                warnings.append(
                    "Weather forecast unavailable."
                )

        window = None

        if pollution and weather:
            window = find_best_window(
                pollution, weather
            )

        hourly_forecast = merge_forecasts(
            pollution, weather
        )

        warnings.append(
            "Forecast-only mode: no linked local "
            "air quality station measurements."
        )

        if not window:
            warnings.append(
                "No recommendation is currently available."
            )

        return response(200, {
            "ok": True,

            "ground": {
                "ground_id": (
                    f"dynamic_{latitude:.6f}_"
                    f"{longitude:.6f}"
                ),
                "name": name,
                "latitude": latitude,
                "longitude": longitude,
                "timezone": "Asia/Kolkata",
                "station": None
            },

            "mode": "forecast_only",

            "latest_pm25": None,
            "measured_at": None,
            "unit": "ug/m3",

            "recommended_window": window,

            "hourly_forecast": hourly_forecast,
            "forecast_hours": len(hourly_forecast),
            "forecast_source": "Open-Meteo",

            "confidence": {
                "level": "low",
                "score": None,
                "age_minutes": None,
                "sample_count": 0,
                "reasons": [
                    "No linked local monitoring station.",
                    "Regional model forecasts only.",
                    "Ground-level conditions may differ."
                ]
            },

            "warnings": warnings,
            "explanation": build_explanation(window),

            "disclaimer": (
                "Forecast-based planning guidance only. "
                "A recommended window does not guarantee "
                "safe air quality or playing conditions."
            )
        })

    except Exception:
        logger.exception(
            "Dynamic recommendation failed"
        )

        return response(500, {
            "ok": False,
            "error": "Recommendation unavailable"
        })