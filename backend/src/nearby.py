import json
import math
import logging

import requests

from search_cache import (
    get_cached_results,
    save_cached_results,
    acquire_rate_limit
)

from nearby_fallback import get_fallback_grounds


logger = logging.getLogger(__name__)

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

DEFAULT_RADIUS = 10000
MAX_RESULTS = 10


def haversine(lat1, lon1, lat2, lon2):
    earth_radius = 6371

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )

    a = min(1, max(0, a))

    return earth_radius * 2 * math.asin(
        math.sqrt(a)
    )


def discover_grounds(latitude, longitude):
    query = f"""
[out:json][timeout:10];
(
  nwr["sport"="cricket"](around:{DEFAULT_RADIUS},{latitude},{longitude});
);
out center;
""".strip()

    headers = {
        "User-Agent": "ClearAirWindow-Hackathon/1.0",
        "Accept": "application/json"
    }

    result = requests.get(
        OVERPASS_URL,
        params={"data": query},
        headers=headers,
        timeout=(3, 12)
    )

    result.raise_for_status()

    data = result.json()

    if not isinstance(data, dict):
        raise RuntimeError(
            "Unexpected Overpass response"
        )

    if data.get("remark"):
        raise RuntimeError(
            "Incomplete Overpass response"
        )

    if not isinstance(data.get("elements"), list):
        raise RuntimeError(
            "Overpass response missing elements"
        )

    grounds = []
    seen = set()

    for item in data["elements"]:
        tags = item.get("tags", {})
        center = item.get("center", {})

        lat = item.get("lat", center.get("lat"))
        lon = item.get("lon", center.get("lon"))

        if lat is None or lon is None:
            continue

        distance = haversine(
            latitude, longitude, lat, lon
        )

        if distance > DEFAULT_RADIUS / 1000:
            continue

        name = (
            tags.get("name")
            or "Unnamed cricket ground"
        )

        duplicate_key = (
            name.lower(),
            round(lat, 4),
            round(lon, 4)
        )

        if duplicate_key in seen:
            continue

        seen.add(duplicate_key)

        grounds.append({
            "ground_id": (
                f"osm_{item['type']}_{item['id']}"
            ),
            "name": name,
            "latitude": lat,
            "longitude": lon,
            "distance_km": round(distance, 2),
            "sport": "cricket",
            "timezone": "Asia/Kolkata",
            "source": "OpenStreetMap"
        })

    grounds.sort(
        key=lambda ground: ground["distance_km"]
    )

    return grounds[:MAX_RESULTS]


def response(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(body, allow_nan=False)
    }


def handler(event, context):
    try:
        params = event.get(
            "queryStringParameters"
        ) or {}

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
                "error": "Valid coordinates are required."
            })

        cache_query = (
            f"nearby:v2:{latitude:.3f}:"
            f"{longitude:.3f}:{DEFAULT_RADIUS}"
        )

        grounds = None
        cache_hit = False
        mode = "live"
        warnings = []

        try:
            cached = get_cached_results(cache_query)

            if cached is not None:
                grounds = cached
                cache_hit = True
                mode = "cached"

            elif acquire_rate_limit():
                grounds = discover_grounds(
                    round(latitude, 3),
                    round(longitude, 3)
                )

                try:
                    save_cached_results(
                        cache_query, grounds
                    )

                except Exception:
                    logger.exception(
                        "Could not save nearby cache"
                    )

            else:
                warnings.append(
                    "Live discovery is temporarily "
                    "rate limited."
                )

        except Exception:
            logger.exception(
                "Live nearby discovery unavailable"
            )

            warnings.append(
                "Live ground discovery is temporarily "
                "unavailable."
            )

        if grounds is None:
            grounds = get_fallback_grounds(
                latitude,
                longitude,
                radius_km=DEFAULT_RADIUS / 1000
            )

            mode = "fallback"

            warnings.append(
                "Showing grounds from the local "
                "directory. Coverage is limited."
            )

        results = []

        for ground in grounds:
            distance = haversine(
                latitude,
                longitude,
                ground["latitude"],
                ground["longitude"]
            )

            if distance <= DEFAULT_RADIUS / 1000:
                results.append({
                    **ground,
                    "distance_km": round(distance, 2)
                })

        results.sort(
            key=lambda ground: ground["distance_km"]
        )

        results = results[:MAX_RESULTS]

        if not results:
            warnings.append(
                "No grounds found in the available "
                "data. Other grounds may exist nearby."
            )

        return response(200, {
            "ok": True,
            "mode": mode,
            "radius_km": DEFAULT_RADIUS / 1000,
            "count": len(results),
            "cached": cache_hit,
            "results": results,
            "warnings": warnings,
            "attribution": (
                "© OpenStreetMap contributors"
                if mode != "fallback"
                else "Clear Air Window local directory"
            ),
            "disclaimer": (
                "Distances are straight-line estimates. "
                "Ground availability and public access "
                "are not verified."
            )
        })

    except Exception:
        logger.exception(
            "Nearby ground discovery failed"
        )

        return response(503, {
            "ok": False,
            "error": (
                "Nearby ground discovery is "
                "temporarily unavailable."
            )
        })