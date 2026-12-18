import json
import logging
import math
import time

from functools import lru_cache
from threading import Lock
from urllib.parse import urlencode
from urllib.request import Request, urlopen


SEARCH_URL = "https://nominatim.openstreetmap.org/search"

logger = logging.getLogger(__name__)

request_lock = Lock()
last_request = 0.0


@lru_cache(maxsize=128)
def search_grounds(query):
    global last_request

    query = query.strip()

    if not 3 <= len(query) <= 150:
        raise ValueError(
            "Search query must contain 3 to 150 characters"
        )

    params = urlencode({
        "q": query,
        "format": "jsonv2",
        "limit": 5,
        "countrycodes": "in",
        "addressdetails": 1
    })

    request = Request(
        f"{SEARCH_URL}?{params}",
        headers={
            "User-Agent": "ClearAirWindow-Hackathon/1.0",
            "Accept": "application/json"
        }
    )

    with request_lock:
        elapsed = time.monotonic() - last_request

        if elapsed < 1:
            time.sleep(1 - elapsed)

        last_request = time.monotonic()

        with urlopen(request, timeout=10) as response:
            data = json.load(response)

    results = []

    for item in data:
        latitude = float(item["lat"])
        longitude = float(item["lon"])

        if not (
            math.isfinite(latitude)
            and math.isfinite(longitude)
            and -90 <= latitude <= 90
            and -180 <= longitude <= 180
        ):
            continue

        address = item.get("address", {})
        display_name = item.get("display_name", "")

        results.append({
            "ground_id": (
                f"osm_{item['osm_type']}_{item['osm_id']}"
            ),
            "name": (
                item.get("name")
                or display_name.split(",")[0]
            ),
            "display_name": display_name,
            "latitude": latitude,
            "longitude": longitude,
            "city": (
                address.get("city")
                or address.get("town")
                or address.get("village")
                or ""
            ),
            "category": item.get("category", ""),
            "type": item.get("type", ""),
            "timezone": "Asia/Kolkata",
            "source": "OpenStreetMap"
        })

    return results


def handler(event, context):
    try:
        params = event.get(
            "queryStringParameters"
        ) or {}

        query = (params.get("q") or "").strip()

        results = search_grounds(query)

        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps({
                "ok": True,
                "query": query,
                "count": len(results),
                "results": results,
                "attribution": "© OpenStreetMap contributors"
            })
        }

    except ValueError as error:
        return {
            "statusCode": 400,
            "body": json.dumps({
                "ok": False,
                "error": str(error)
            })
        }

    except Exception:
        logger.exception("Ground search failed")

        return {
            "statusCode": 503,
            "body": json.dumps({
                "ok": False,
                "error": "Location search unavailable"
            })
        }