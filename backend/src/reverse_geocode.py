
import json
import math
import logging
import requests

from search_cache import (
    get_cached_results,
    save_cached_results,
    acquire_rate_limit,
)

logger = logging.getLogger(__name__)

NOMINATIM_URL = (
    "https://nominatim.openstreetmap.org/reverse"
)


def response(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(body, ensure_ascii=False),
    }


def reverse_geocode(latitude, longitude):

    cache_key = (
        f"reverse:v1:{latitude:.3f}:{longitude:.3f}"
    )

    cached = get_cached_results(cache_key)

    if cached is not None:
        return cached

    if not acquire_rate_limit():
        raise RuntimeError("Location service is busy.")

    result = requests.get(
        NOMINATIM_URL,
        params={
            "lat": latitude,
            "lon": longitude,
            "format": "jsonv2",
            "addressdetails": 1,
            "accept-language": "en",
        },
        headers={
            "User-Agent": (
                "ClearAirWindow-Hackathon/2.0 "
                "(https://github.com/"
                "khushalcodess/clear-air-window)"
            ),
            "Accept": "application/json",
        },
        timeout=(5, 10),
    )

    result.raise_for_status()

    data = result.json()
    address = data.get("address") or {}

    city = (
        address.get("city")
        or address.get("town")
        or address.get("municipality")
        or address.get("village")
        or address.get("city_district")
    )

    locality = (
        address.get("suburb")
        or address.get("neighbourhood")
        or address.get("quarter")
        or city
    )

    if not city:
        raise ValueError("City could not be detected.")

    if address.get("country_code") != "in":
        raise ValueError("Only India is supported.")

    location = {
        "city": city,
        "locality": locality,
        "state": address.get("state"),
        "country": address.get("country"),
        "source": "OpenStreetMap",
    }

    save_cached_results(cache_key, location)

    return location


def handler(event, context):

    params = event.get("queryStringParameters") or {}

    try:
        latitude = float(params.get("lat", ""))
        longitude = float(params.get("lon", ""))

        if not (
            math.isfinite(latitude)
            and math.isfinite(longitude)
            and 6 <= latitude <= 38
            and 68 <= longitude <= 98
        ):
            raise ValueError()

    except (ValueError, TypeError):
        return response(400, {
            "ok": False,
            "error": "Invalid coordinates.",
        })

    try:
        location = reverse_geocode(
            latitude, longitude
        )

        return response(200, {
            "ok": True,
            "latitude": latitude,
            "longitude": longitude,
            **location,
        })

    except ValueError as exc:
        return response(422, {
            "ok": False,
            "error": str(exc),
        })

    except RuntimeError:
        return response(429, {
            "ok": False,
            "error": "Location service is busy. Try again shortly.",
        })

    except Exception:
        logger.exception("Reverse geocoding failed")

        return response(503, {
            "ok": False,
            "error": "Unable to detect your city.",
        })
