import json
import logging
import math

from urllib.parse import urlencode
from urllib.request import Request, urlopen

from search_cache import (
    get_cached_results,
    save_cached_results,
    acquire_rate_limit
)


SEARCH_URL = "https://nominatim.openstreetmap.org/search"

logger = logging.getLogger(__name__)


class RateLimitError(Exception):
    pass


def search_grounds(query):
    query = " ".join(query.strip().split())

    if not 3 <= len(query) <= 150:
        raise ValueError(
            "Search query must contain 3 to 150 characters"
        )

    cached = get_cached_results(query)

    if cached is not None:
        return cached, True

    if not acquire_rate_limit():
        raise RateLimitError(
            "Please wait a few seconds before searching again"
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

    save_cached_results(query, results)

    return results, False


def response(status, body, extra_headers=None):
    headers = {
        "Content-Type": "application/json"
    }

    if extra_headers:
        headers.update(extra_headers)

    return {
        "statusCode": status,
        "headers": headers,
        "body": json.dumps(body)
    }


def handler(event, context):
    try:
        params = event.get(
            "queryStringParameters"
        ) or {}

        query = (params.get("q") or "").strip()

        results, cached = search_grounds(query)

        return response(200, {
            "ok": True,
            "query": query,
            "count": len(results),
            "cached": cached,
            "results": results,
            "attribution": "© OpenStreetMap contributors"
        })

    except ValueError as error:
        return response(400, {
            "ok": False,
            "error": str(error)
        })

    except RateLimitError as error:
        return response(429, {
            "ok": False,
            "error": str(error)
        }, {
            "Retry-After": "2"
        })

    except Exception:
        logger.exception("Ground search failed")

        return response(503, {
            "ok": False,
            "error": "Location search unavailable"
        })