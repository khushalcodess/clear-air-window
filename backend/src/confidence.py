from datetime import datetime, timezone


def calculate_confidence(readings, distance_km):
    if not readings:
        return {
            "level": "low",
            "score": 0,
            "data_age_minutes": None,
            "sample_count": 0,
            "reasons": ["No pollution readings available"]
        }

    latest = max(readings, key=lambda r: r["timestamp"])

    measured_at = datetime.fromisoformat(
        latest["timestamp"].replace("Z", "+00:00")
    )

    age_minutes = max(
        0,
        (datetime.now(timezone.utc) - measured_at)
        .total_seconds() / 60
    )

    sample_count = len(readings)
    score = 100
    reasons = []

    if age_minutes > 180:
        score -= 40
        reasons.append("Pollution data is stale")
    elif age_minutes > 60:
        score -= 20
        reasons.append("Pollution data is over one hour old")

    if sample_count < 6:
        score -= 40
        reasons.append("Limited historical pollution data")
    elif sample_count < 24:
        score -= 20
        reasons.append("Historical dataset is still growing")

    if distance_km > 3:
        score -= 20
        reasons.append("Monitoring station is over 3 km away")
    elif distance_km > 1:
        score -= 10
        reasons.append("Pollution is measured away from the ground")

    # Unvalidated weather-based scoring limits confidence.
    score = max(0, min(score, 70))

    if sample_count < 6 or age_minutes > 180:
        score = min(score, 39)

    level = "moderate" if score >= 40 else "low"

    return {
        "level": level,
        "score": score,
        "data_age_minutes": round(age_minutes),
        "sample_count": sample_count,
        "reasons": reasons
    }


def generate_explanation(window, pm25, confidence):
    if window is None:
        return "No upcoming daytime practice window is available."

    explanation = [
        "This window has the lowest relative score "
        "among the evaluated practice hours.",

        f"Latest measured PM2.5 is {pm25:.2f} ug/m3.",

        f"Forecast average wind speed is "
        f"{window['average_wind_kmh']} km/h.",

        f"Forecast average temperature is "
        f"{window['average_temperature']} degrees Celsius.",

        f"Recommendation confidence is {confidence['level']}."
    ]

    explanation.extend(confidence["reasons"])

    explanation.append(
        "This is a weather-based estimate, not a "
        "PM2.5 forecast or guarantee of safe outdoor practice."
    )

    return " ".join(explanation)