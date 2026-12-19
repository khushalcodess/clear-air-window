import math


def haversine(lat1, lon1, lat2, lon2):
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )

    return 6371 * 2 * math.asin(
        math.sqrt(min(1, max(0, a)))
    )


def format_ground(item):
    address = item.get("address") or {}
    tags = item.get("extratags") or {}
    names = item.get("namedetails") or {}

    latitude = float(item["lat"])
    longitude = float(item["lon"])

    if not (
        math.isfinite(latitude)
        and math.isfinite(longitude)
        and -90 <= latitude <= 90
        and -180 <= longitude <= 180
    ):
        raise ValueError("Invalid ground coordinates")

    locality = (
        address.get("neighbourhood")
        or address.get("suburb")
        or address.get("town")
        or address.get("city")
        or address.get("village")
        or ""
    )

    original_name = (
        names.get("name:en")
        or item.get("name")
        or names.get("name")
        or ""
    )

    name = original_name

    if not name or name.strip().lower() == "cricket ground":
        name = (
            f"Cricket Ground - {locality}"
            if locality
            else "Unnamed Cricket Ground"
        )

    osm_type = item["osm_type"]
    osm_id = item["osm_id"]

    return {
        "ground_id": f"osm_{osm_type}_{osm_id}",
        "name": name,
        "original_name": original_name,
        "locality": locality,
        "address": item.get("display_name", ""),
        "latitude": latitude,
        "longitude": longitude,
        "city": (
            address.get("city")
            or address.get("town")
            or address.get("state_district")
            or ""
        ),
        "state": address.get("state", ""),
        "postcode": address.get("postcode", ""),
        "country": address.get("country", ""),
        "sport": tags.get("sport"),
        "type": item.get("type"),
        "access": tags.get("access", "unknown"),
        "timezone": "Asia/Kolkata",
        "source": "OpenStreetMap",
        "map_url": (
            f"https://www.openstreetmap.org/"
            f"{osm_type}/{osm_id}"
        ),
        "directions_url": (
            "https://www.google.com/maps/dir/"
            f"?api=1&destination={latitude},{longitude}"
        )
    }


def filter_nearby(
    grounds,
    latitude,
    longitude,
    radius_km=10
):
    results = []
    seen = set()

    for ground in grounds:
        ground_id = ground["ground_id"]

        if ground_id in seen:
            continue

        distance = haversine(
            latitude,
            longitude,
            ground["latitude"],
            ground["longitude"]
        )

        if distance <= radius_km:
            seen.add(ground_id)

            results.append({
                **ground,
                "distance_km": round(distance, 2)
            })

    return sorted(
        results,
        key=lambda ground: ground["distance_km"]
    )