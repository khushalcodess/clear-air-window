"""
find_grounds.py  (NEW file -> backend/src/find_grounds.py)

One endpoint for the whole UI:   GET /find

  GPS button   /find?lat=21.17&lon=72.83
               -> grounds within 10 km of the person, best 3

  Search box   /find?q=Pune
               /find?q=Brabourne Stadium Mumbai Maharashtra
               The text is looked up once; if it is a city / locality the 4 best
               grounds there are returned, if it is a specific place that ground
               is returned with its address.

Forecast scoring is done by your existing ranking.rank_grounds().
"""

import json
import math
import logging

from ground_details import format_ground, filter_nearby, haversine
from nearby_fallback import get_fallback_grounds
from ground_search import (
    lookup_place,
    classify_place,
    discover_near,
    looks_like_ground,
)
from ranking import rank_grounds

logger = logging.getLogger(__name__)


class PlaceNotFound(Exception):
    pass

RADIUS_KM = 10
GPS_LIMIT = 3
CITY_LIMIT = 4
GROUND_LIMIT = 3


def response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, ensure_ascii=False, allow_nan=False),
    }


def _valid_india(lat, lon):
    return (
        math.isfinite(lat) and math.isfinite(lon)
        and 6 <= lat <= 38 and 68 <= lon <= 98
    )


def _with_curated(nearby, lat, lon):
    """Add the hand-checked grounds from grounds.json when they are in range
    and not already found on OpenStreetMap (same spot within 250 m)."""
    try:
        curated = get_fallback_grounds(lat, lon, RADIUS_KM)
    except Exception:
        logger.exception("Curated ground directory unavailable")
        return nearby

    merged = list(nearby)

    for ground in curated:
        already_there = any(
            haversine(
                ground["latitude"], ground["longitude"],
                other["latitude"], other["longitude"],
            ) < 0.25
            for other in merged
        )
        if already_there:
            continue

        merged.append({
            **ground,
            "address": "Curated local ground",
            "locality": "",
            "access": "unknown",
            "map_url": None,
            "directions_url": (
                "https://www.google.com/maps/dir/"
                f"?api=1&destination={ground['latitude']},{ground['longitude']}"
            ),
        })

    merged.sort(key=lambda g: g["distance_km"])
    return merged


def _build(mode, query, center, ranked, limit, warnings, discovered):
    results = ranked["results"][:limit]

    notes = list(warnings)

    if not discovered:
        notes.append(
            "No mapped cricket grounds were found here. "
            "Try a city name or a ground name."
        )
    elif not ranked["best_ground"]:
        notes.append("No practice recommendation is currently available.")
    elif ranked["available_count"] > 1:
        notes.append(
            "Nearby grounds share similar regional forecasts, "
            "so differences between them are often small."
        )

    notes.append("Search coverage depends on OpenStreetMap and may be incomplete.")

    return {
        "ok": True,
        "mode": mode,
        "query": query,
        "center": center,
        "radius_km": RADIUS_KM if mode != "ground" else None,
        "discovered_count": discovered,
        "best_ground": ranked["best_ground"],
        "results": results,
        "warnings": notes,
        "forecast_source": ranked["forecast_source"],
        "attribution": "© OpenStreetMap contributors",
        "disclaimer": ranked["disclaimer"],
    }


def _gps(lat, lon):
    grounds = discover_near(lat, lon, RADIUS_KM)
    nearby = _with_curated(filter_nearby(grounds, lat, lon, RADIUS_KM), lat, lon)
    ranked = rank_grounds(nearby)
    center = {"latitude": lat, "longitude": lon, "label": "Your location"}
    return _build("gps", None, center, ranked, GPS_LIMIT, [], len(nearby))


def _search(query):
    items = lookup_place(query)

    if not items:
        raise PlaceNotFound("No place found. Check the spelling or add the city name.")

    top = items[0]

    if classify_place(top) == "area":
        lat, lon = float(top["lat"]), float(top["lon"])
        grounds = discover_near(lat, lon, RADIUS_KM)
        nearby = _with_curated(filter_nearby(grounds, lat, lon, RADIUS_KM), lat, lon)
        ranked = rank_grounds(nearby)
        center = {
            "latitude": lat,
            "longitude": lon,
            "label": top.get("display_name", query),
        }
        return _build("city", query, center, ranked, CITY_LIMIT, [], len(nearby))

    # a specific place: keep matches that look like cricket grounds
    matches = [i for i in items if looks_like_ground(i)]
    warnings = []

    if not matches:
        matches = items[:GROUND_LIMIT]
        warnings.append(
            "This match may not be a cricket ground. "
            "Check the address before travelling."
        )

    candidates = []
    for item in matches[:GROUND_LIMIT]:
        try:
            candidates.append(format_ground(item))
        except (ValueError, KeyError, TypeError):
            continue

    ranked = rank_grounds(candidates)
    center = {
        "latitude": candidates[0]["latitude"],
        "longitude": candidates[0]["longitude"],
        "label": candidates[0]["address"],
    } if candidates else None

    return _build("ground", query, center, ranked, GROUND_LIMIT, warnings, len(candidates))


def handler(event, context):
    try:
        params = event.get("queryStringParameters") or {}
        query = " ".join((params.get("q") or "").split())

        if query:
            return response(200, _search(query))

        try:
            lat = float(params.get("lat", ""))
            lon = float(params.get("lon", ""))
        except (TypeError, ValueError):
            return response(400, {
                "ok": False,
                "error": "Provide a search text (q) or coordinates (lat, lon).",
            })

        if not _valid_india(lat, lon):
            return response(400, {
                "ok": False,
                "error": "Coordinates must be inside India.",
            })

        return response(200, _gps(lat, lon))

    except PlaceNotFound as exc:
        return response(404, {"ok": False, "error": str(exc)})

    except ValueError as exc:
        return response(422, {"ok": False, "error": str(exc)})

    except RuntimeError as exc:
        logger.exception("Ground search unavailable")
        return response(503, {
            "ok": False,
            "error": str(exc) or "Ground search is temporarily unavailable.",
        })

    except Exception:
        logger.exception("Find grounds failed")
        return response(503, {
            "ok": False,
            "error": "Ground search is temporarily unavailable. Please try again.",
        })