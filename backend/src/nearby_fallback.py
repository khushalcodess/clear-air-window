import json
import math

from pathlib import Path


def distance_km(lat1, lon1, lat2, lon2):
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )

    a = min(1, max(0, a))

    return 6371 * 2 * math.asin(math.sqrt(a))


def get_fallback_grounds(
    latitude,
    longitude,
    radius_km=10
):
    path = Path(__file__).with_name("grounds.json")

    with path.open(encoding="utf-8") as file:
        known_grounds = json.load(file)

    results = []

    for ground in known_grounds:
        distance = distance_km(
            latitude,
            longitude,
            ground["latitude"],
            ground["longitude"]
        )

        if distance <= radius_km:
            results.append({
                "ground_id": ground["ground_id"],
                "name": ground["name"],
                "latitude": ground["latitude"],
                "longitude": ground["longitude"],
                "distance_km": round(distance, 2),
                "sport": "cricket",
                "timezone": "Asia/Kolkata",
                "source": "Local ground directory"
            })

    results.sort(
        key=lambda ground: ground["distance_km"]
    )

    return results[:10]