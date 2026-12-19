import json
import math
import logging

from ground_search import search_cricket_grounds
from ground_details import filter_nearby
from ranking import rank_grounds


logger = logging.getLogger(__name__)


def response(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(
            body,
            ensure_ascii=False,
            allow_nan=False
        )
    }


def handler(event, context):
    try:
        params = event.get(
            "queryStringParameters"
        ) or {}

        location = " ".join(
            params.get("location", "").strip().split()
        )

        if not 2 <= len(location) <= 100:
            return response(400, {
                "ok": False,
                "error": "Enter a valid city or locality."
            })

        try:
            latitude = float(params.get("lat", ""))
            longitude = float(params.get("lon", ""))
            radius = float(params.get("radius", "10"))

            if not (
                math.isfinite(latitude)
                and math.isfinite(longitude)
                and math.isfinite(radius)
                and 6 <= latitude <= 38
                and 68 <= longitude <= 98
                and 1 <= radius <= 25
            ):
                raise ValueError()

        except (ValueError, TypeError):
            return response(400, {
                "ok": False,
                "error": "Invalid coordinates or radius."
            })

        grounds = search_cricket_grounds(location)

        nearby = filter_nearby(
            grounds,
            latitude,
            longitude,
            radius
        )

        ranked = rank_grounds(nearby)

        warnings = [
            "Search coverage may be incomplete.",
            "Forecasts are regional model estimates.",
            "Ground access is not verified."
        ]

        if not nearby:
            warnings.append(
                "No matching cricket grounds were found "
                "within the selected radius."
            )

        elif not ranked["best_ground"]:
            warnings.append(
                "No practice recommendation is currently available."
            )

        return response(200, {
            "ok": True,
            "location": location,
            "radius_km": radius,
            "discovery_mode": "search_based",
            "discovered_count": len(grounds),
            "nearby_count": len(nearby),
            **ranked,
            "warnings": warnings,
            "attribution": "© OpenStreetMap contributors"
        })

    except Exception:
        logger.exception(
            "Ground comparison failed"
        )

        return response(503, {
            "ok": False,
            "error": (
                "Ground comparison is temporarily "
                "unavailable. Please try again later."
            )
        })