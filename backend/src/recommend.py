import json
import os
import logging
import urllib.request
import urllib.parse

from pathlib import Path
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key

from scoring import find_best_window
from confidence import (
    calculate_confidence,
    generate_explanation
)

dynamodb = boto3.resource("dynamodb")
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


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


def get_weather(latitude, longitude):
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "wind_speed_10m,"
            "precipitation"
        ),
        "timezone": "Asia/Kolkata",
        "forecast_days": 2,
        "wind_speed_unit": "kmh"
    }

    url = (
        "https://api.open-meteo.com/v1/forecast?"
        + urllib.parse.urlencode(params)
    )

    with urllib.request.urlopen(
        url, timeout=10
    ) as result:
        return json.load(result)["hourly"]


def handler(event, context):
    try:
        params = event.get(
            "queryStringParameters"
        ) or {}

        ground_id = params.get(
            "ground_id", "surat_01"
        )

        config_path = Path(
            __file__
        ).with_name("grounds.json")

        with config_path.open(
            encoding="utf-8"
        ) as file:
            grounds = json.load(file)

        ground = next(
            (
                item for item in grounds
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

        readings = result.get("Items", [])

        if not readings:
            return response(200, {
                "ok": True,
                "ground": ground,
                "latest_pm25": None,
                "recommended_window": None,
                "confidence": {
                    "level": "low",
                    "score": 0,
                    "sample_count": 0,
                    "data_age_minutes": None
                },
                "explanation": (
                    "No pollution readings available."
                )
            })

        latest = readings[0]
        pm25 = float(latest["pm25"])

        confidence = calculate_confidence(
            readings,
            station["distance_km"]
        )

        window = None

        if confidence["data_age_minutes"] > 180:
            explanation = (
                "Pollution data is stale. "
                "No practice window is recommended."
            )
        else:
            hourly = get_weather(
                ground["latitude"],
                ground["longitude"]
            )

            window = find_best_window(
                hourly, pm25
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
            "measured_at": latest["timestamp"],
            "recommended_window": window,
            "confidence": confidence,
            "explanation": explanation,
            "disclaimer": (
                "Estimated relative suitability only. "
                "Not a guarantee of safe outdoor practice."
            )
        })

    except Exception:
        logger.exception("Recommendation failed")

        return response(500, {
            "ok": False,
            "error": "Recommendation unavailable"
        })