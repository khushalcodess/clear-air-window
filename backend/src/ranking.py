import logging

from concurrent.futures import ThreadPoolExecutor

from forecast import get_pm25_forecast
from weather import get_weather_forecast
from scoring import find_best_window


logger = logging.getLogger(__name__)

MAX_GROUNDS = 5


def evaluate_ground(ground):
    try:
        latitude = ground["latitude"]
        longitude = ground["longitude"]

        pollution = get_pm25_forecast(
            latitude, longitude
        )

        weather = get_weather_forecast(
            latitude, longitude
        )

        window = find_best_window(
            pollution, weather
        )

        if not window:
            return {
                **ground,
                "status": "no_window",
                "recommended_window": None,
                "rank": None
            }

        return {
            **ground,
            "status": "available",
            "recommended_window": window,
            "score": window["score"],
            "confidence": {
                "level": "low",
                "mode": "forecast_only",
                "reason": (
                    "Regional model forecasts. "
                    "No linked ground-level monitoring station."
                )
            }
        }

    except Exception:
        logger.exception(
            "Ground evaluation failed"
        )

        return {
            **ground,
            "status": "forecast_unavailable",
            "recommended_window": None,
            "rank": None
        }


def rank_grounds(grounds):
    candidates = sorted(
        grounds,
        key=lambda g: g.get(
            "distance_km", float("inf")
        )
    )[:MAX_GROUNDS]

    with ThreadPoolExecutor(max_workers=3) as executor:
        evaluated = list(
            executor.map(
                evaluate_ground,
                candidates
            )
        )

    available = [
        g for g in evaluated
        if g["status"] == "available"
    ]

    unavailable = [
        g for g in evaluated
        if g["status"] != "available"
    ]

    # Nearby grounds share one forecast grid cell, so scores are often equal.
    # Round before comparing so noise (0.04 km of visibility) cannot beat distance.
    available.sort(
        key=lambda g: (
            round(g["score"]),
            -round(
                g["recommended_window"]["minimum_visibility_km"]
            ),
            g.get("distance_km", float("inf")),
            g["ground_id"]
        )
    )

    for index, ground in enumerate(
        available, start=1
    ):
        ground["rank"] = index
        ground["recommended"] = index == 1

    for ground in unavailable:
        ground["recommended"] = False

    return {
        "count": len(evaluated),
        "available_count": len(available),
        "best_ground": (
            available[0] if available else None
        ),
        "results": available + unavailable,
        "forecast_source": "Open-Meteo",
        "disclaimer": (
            "Recommendations compare predicted conditions "
            "among evaluated grounds only. "
            "Actual ground conditions and public access "
            "are not guaranteed."
        )
    }