import json
import os
import logging

from pathlib import Path
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor

import boto3
from boto3.dynamodb.conditions import Key

from forecast import get_pm25_forecast
from weather import get_weather_forecast
from scoring import find_best_window
from confidence import (
    calculate_confidence,
    generate_explanation
)


dynamodb = boto3.resource("dynamodb")

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

DISCLAIMER = (
    "Regional forecast estimates only. "
    "Not a guarantee of safe outdoor practice."
)


def json_default(value):
    if isinstance(value, Decimal):
        return float(value)

    raise TypeError("Unsupported JSON value")


def response(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(
            body,
            default=json_default
        )
    }


def load_grounds():
    config_path = Path(
        __file__
    ).with_name("grounds.json")

    with config_path.open(
        encoding="utf-8"
    ) as file:
        return json.load(file)


def get_station_readings(station):
    table = dynamodb.Table(
        os.environ["TABLE_NAME"]
    )

    result = table.query(
        KeyConditionExpression=Key(
            "sensor_id"
        ).eq(str(station["sensor_id"])),
        ScanIndexForward=False,
        Limit=48
    )

    return result.get("Items", [])


def merge_forecasts(pollution, weather):
    weather_map = {
        item["timestamp"]: item
        for item in weather
    }

    return [
        {
            **item,
            **weather_map.get(item["timestamp"], {})
        }
        for item in pollution
    ]


def handler(event, context):
    try:
        params = event.get(
            "queryStringParameters"
        ) or {}

        ground_id = params.get(
            "ground_id", "surat_01"
        )

        ground = next(
            (
                item for item in load_grounds()
                if item["ground_id"] == ground_id
            ),
            None
        )

        if ground is None:
            return response(404, {
                "ok": False,
                "error": "Ground not found"
            })

        station = ground["station"]
        readings = get_station_readings(station)

        latest = readings[0] if readings else None

        pm25 = (
            float(latest["pm25"])
            if latest else None
        )

        confidence = calculate_confidence(
            readings,
            station["distance_km"]
        )

        latitude = ground["latitude"]
        longitude = ground["longitude"]

        pollution = []
        weather = []
        warnings = []

        with ThreadPoolExecutor(
            max_workers=2
        ) as executor:

            pollution_task = executor.submit(
                get_pm25_forecast,
                latitude,
                longitude
            )

            weather_task = executor.submit(
                get_weather_forecast,
                latitude,
                longitude
            )

            try:
                pollution = pollution_task.result()
            except Exception:
                logger.exception(
                    "PM2.5 forecast unavailable"
                )
                warnings.append(
                    "PM2.5 forecast unavailable"
                )

            try:
                weather = weather_task.result()
            except Exception:
                logger.exception(
                    "Weather forecast unavailable"
                )
                warnings.append(
                    "Weather forecast unavailable"
                )

        hourly_forecast = merge_forecasts(
            pollution,
            weather
        )

        window = None
        age = confidence["data_age_minutes"]

        if not readings:
            warnings.append(
                "No station measurements available"
            )

        elif age is not None and age > 180:
            warnings.append(
                "Latest station measurement is stale"
            )

        if not pollution or not weather:
            confidence["level"] = "low"
            confidence["score"] = min(
                confidence["score"], 39
            )

            explanation = (
                "Required forecast data is unavailable. "
                "No practice window is recommended."
            )

        elif not readings:
            explanation = (
                "Forecast data is available, but local "
                "station measurements are unavailable. "
                "No practice window is recommended."
            )

        elif age is not None and age > 180:
            explanation = (
                "Station measurements are stale. "
                "Forecasts are displayed, but no practice "
                "window is recommended."
            )

        else:
            window = find_best_window(
                pollution,
                weather
            )

            explanation = generate_explanation(
                window,
                pm25,
                confidence
            )

        return response(200, {
            "ok": True,
            "ground": ground,
            "latest_pm25": pm25,
            "unit": "ug/m3",
            "measured_at": (
                latest["timestamp"]
                if latest else None
            ),
            "recommended_window": window,
            "hourly_forecast": hourly_forecast,
            "forecast_source": "Open-Meteo",
            "forecast_hours": len(hourly_forecast),
            "confidence": confidence,
            "warnings": warnings,
            "explanation": explanation,
            "disclaimer": DISCLAIMER
        })

    except Exception:
        logger.exception("Recommendation failed")

        return response(500, {
            "ok": False,
            "error": "Recommendation unavailable"
        })