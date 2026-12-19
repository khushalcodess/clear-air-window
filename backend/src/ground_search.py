import requests

from ground_details import format_ground
from search_cache import (
    get_cached_results,
    save_cached_results,
    acquire_rate_limit
)


NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"


def search_cricket_grounds(location):
    location = " ".join(location.strip().split())

    if not 2 <= len(location) <= 100:
        raise ValueError("Enter a valid location.")

    query = f"Cricket ground, {location}, India"
    cache_key = f"cricket-search:v2:{query}"

    cached = get_cached_results(cache_key)

    if cached is not None:
        return cached

    if not acquire_rate_limit():
        raise RuntimeError(
            "Search is busy. Please try again shortly."
        )

    response = requests.get(
        NOMINATIM_URL,
        params={
            "q": query,
            "format": "jsonv2",
            "limit": 10,
            "countrycodes": "in",
            "addressdetails": 1,
            "namedetails": 1,
            "extratags": 1,
            "accept-language": "en"
        },
        headers={
            "User-Agent": (
                "ClearAirWindow-Hackathon/2.0 "
                "(https://github.com/khushalcodess/clear-air-window)"
            ),
            "Accept": "application/json"
        },
        timeout=(5, 12)
    )

    response.raise_for_status()

    grounds = []
    seen = set()

    for item in response.json():
        tags = item.get("extratags") or {}
        sports = (tags.get("sport") or "").lower().split(";")

        name = (item.get("name") or "").lower()

        if "cricket" not in sports and "cricket" not in name:
            continue

        try:
            ground = format_ground(item)
        except (ValueError, KeyError, TypeError):
            continue

        if ground["ground_id"] in seen:
            continue

        seen.add(ground["ground_id"])
        grounds.append(ground)

    save_cached_results(cache_key, grounds)

    return grounds