import json
import os
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import boto3

ssm = boto3.client("ssm")
dynamodb = boto3.resource("dynamodb")


def handler(event, context):
    table = dynamodb.Table(os.environ["TABLE_NAME"])

    api_key = ssm.get_parameter(
        Name="/clear-air-window/openaq-api-key",
        WithDecryption=True
    )["Parameter"]["Value"]

    config_path = Path(__file__).with_name("grounds.json")

    with config_path.open(encoding="utf-8") as file:
        grounds = json.load(file)

    stations = {
        ground["station"]["sensor_id"]: ground["station"]
        for ground in grounds
    }

    stored = 0
    errors = []

    for sensor_id, station in stations.items():
        location_id = station["location_id"]

        try:
            url = (
                "https://api.openaq.org/v3/locations/"
                f"{location_id}/latest"
            )

            request = urllib.request.Request(
                url,
                headers={"X-API-Key": api_key}
            )

            with urllib.request.urlopen(
                request, timeout=10
            ) as response:
                data = json.load(response, parse_float=Decimal)

            reading = next(
                (
                    item for item in data["results"]
                    if item["sensorsId"] == sensor_id
                ),
                None
            )

            if reading is None:
                raise ValueError("PM2.5 reading unavailable")

            value = Decimal(str(reading["value"]))

            if not value.is_finite() or value < 0:
                raise ValueError("Invalid PM2.5 reading")

            table.put_item(
                Item={
                    "sensor_id": str(sensor_id),
                    "timestamp": reading["datetime"]["utc"],
                    "location_id": location_id,
                    "station_name": station["name"],
                    "pm25": value,
                    "unit": "ug/m3",
                    "ingested_at": datetime.now(
                        timezone.utc
                    ).isoformat()
                }
            )

            stored += 1

        except Exception as error:
            errors.append({
                "sensor_id": sensor_id,
                "error": str(error)
            })

    result = {
        "ok": not errors,
        "stations": len(stations),
        "stored": stored,
        "errors": errors
    }

    print(json.dumps(result))

    if errors:
        raise RuntimeError(json.dumps(result))

    return result