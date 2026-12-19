"""
ground_search.py  (replaces backend/src/ground_search.py)

Cricket ground lookup through OpenStreetMap Nominatim only (no Overpass).
Data (c) OpenStreetMap contributors, ODbL.

Public functions
  search_cricket_grounds(location)  old behaviour, kept so nothing else breaks
  lookup_place(query)               raw Nominatim lookup (cached), used to tell
                                    "city/area" apart from "specific ground"
  classify_place(item)              "area" or "ground"
  discover_near(lat, lon, km)       grounds inside a box around a point (cached)
  is_cricket_ground(item)           strict filter used for discovery
  looks_like_ground(item)           loose filter used for name searches
"""

import math
import logging

import requests

from ground_details import format_ground, haversine
from search_cache import (
    get_cached_results,
    save_cached_results,
    acquire_rate_limit,
)

logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = (
    "ClearAirWindow-Hackathon/2.0 "
    "(https://github.com/khushalcodess/clear-air-window)"
)

# Several queries because OSM names vary: "XYZ Cricket Ground",
# "Narendra Modi Stadium", unnamed "pitch" objects tagged sport=cricket ...
DISCOVERY_QUERIES = ["cricket", "stadium", "pitch"]

PLACE_CLASSES = {"place", "boundary"}
MIN_AREA_PLACE_RANK = 12  # below this = state / region, too large to search

NAME_HINTS = (
    "cricket", "stadium", "ground", "maidan", "gymkhana",
    "academy", "turf", "nets", "sports complex",
)


# ---------------------------------------------------------------- helpers

def _normalize(text):
    return " ".join(text.strip().split())


def _nominatim(params):
    """One Nominatim call. Waits for the shared rate-limit slot (1 req/sec)."""
    if not acquire_rate_limit():
        raise RuntimeError("Search is busy. Please try again shortly.")

    response = requests.get(
        NOMINATIM_URL,
        params={
            "format": "jsonv2",
            "countrycodes": "in",
            "addressdetails": 1,
            "namedetails": 1,
            "extratags": 1,
            "accept-language": "en",
            **params,
        },
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        timeout=(5, 12),
    )
    response.raise_for_status()
    return response.json()


def _sports(item):
    tags = item.get("extratags") or {}
    return [s.strip() for s in (tags.get("sport") or "").lower().split(";")]


def is_cricket_ground(item):
    """Strict: tagged sport=cricket, or 'cricket' in the name."""
    name = (item.get("name") or "").lower()
    return "cricket" in _sports(item) or "cricket" in name


def looks_like_ground(item):
    """Loose: used when the person typed a specific ground name."""
    if is_cricket_ground(item):
        return True
    name = (item.get("name") or "").lower()
    return any(hint in name for hint in NAME_HINTS)


def classify_place(item):
    """'area' for a city / locality, 'ground' for anything more specific.

    Raises ValueError when the match is a whole state or region.
    """
    if item.get("category", item.get("class")) in PLACE_CLASSES:
        if int(item.get("place_rank") or 30) < MIN_AREA_PLACE_RANK:
            raise ValueError(
                "Please enter a city or locality, "
                "or a ground name with its city."
            )
        return "area"
    return "ground"


def _viewbox(lat, lon, radius_km):
    dlat = radius_km / 111.0
    dlon = radius_km / (111.0 * max(math.cos(math.radians(lat)), 0.01))
    # Nominatim order: left(lon_min), top(lat_max), right(lon_max), bottom(lat_min)
    return f"{lon - dlon},{lat + dlat},{lon + dlon},{lat - dlat}"


def _dedupe(grounds):
    """Same ground often exists as several OSM objects (stadium + pitches)."""
    unique = []
    for ground in grounds:
        duplicate = any(
            ground["name"].lower() == other["name"].lower()
            and haversine(
                ground["latitude"], ground["longitude"],
                other["latitude"], other["longitude"],
            ) < 0.15
            for other in unique
        )
        if not duplicate:
            unique.append(ground)
    return unique


# ------------------------------------------------------------- public API

def lookup_place(query):
    """Raw Nominatim results (max 5) for a free-text query, cached 24 h."""
    query = _normalize(query)

    if not 2 <= len(query) <= 100:
        raise ValueError("Enter a valid location or ground name.")

    cache_key = f"lookup:v1:{query}"
    cached = get_cached_results(cache_key)
    if cached is not None:
        return cached

    items = _nominatim({"q": f"{query}, India", "limit": 5})
    save_cached_results(cache_key, items)
    return items


def discover_near(latitude, longitude, radius_km=10):
    """Cricket grounds inside a box around a point.

    Returns formatted grounds (see ground_details.format_ground) WITHOUT
    distances; apply ground_details.filter_nearby() with the real position.
    Raises RuntimeError if every Nominatim query failed.
    """
    cache_key = f"discover:v1:{latitude:.2f}:{longitude:.2f}:{int(radius_km)}"
    cached = get_cached_results(cache_key)
    if cached is not None:
        return cached

    box = _viewbox(latitude, longitude, radius_km + 1)
    grounds, seen, failures = [], set(), 0

    for query in DISCOVERY_QUERIES:
        try:
            items = _nominatim(
                {"q": query, "viewbox": box, "bounded": 1, "limit": 40}
            )
        except Exception:
            logger.exception("Nominatim discovery query failed: %s", query)
            failures += 1
            continue

        for item in items:
            if not is_cricket_ground(item):
                continue
            try:
                ground = format_ground(item)
            except (ValueError, KeyError, TypeError):
                continue
            if ground["ground_id"] in seen:
                continue
            seen.add(ground["ground_id"])
            grounds.append(ground)

    if failures == len(DISCOVERY_QUERIES):
        raise RuntimeError("Ground discovery is unavailable.")

    grounds = _dedupe(grounds)

    # Cache only complete runs, so a partial failure is not remembered for 24 h
    if failures == 0:
        save_cached_results(cache_key, grounds)

    return grounds


def search_cricket_grounds(location):
    """Old behaviour: 'Cricket ground, <location>, India' (used by /compare)."""
    location = _normalize(location)

    if not 2 <= len(location) <= 100:
        raise ValueError("Enter a valid location.")

    query = f"Cricket ground, {location}, India"
    cache_key = f"cricket-search:v2:{query}"

    cached = get_cached_results(cache_key)
    if cached is not None:
        return cached

    grounds, seen = [], set()

    for item in _nominatim({"q": query, "limit": 10}):
        if not is_cricket_ground(item):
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