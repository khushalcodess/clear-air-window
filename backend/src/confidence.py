from datetime import datetime, timezone


def calculate_confidence(readings, distance_km):
    if not readings:
        return {
            "level": "low",
            "score": 0,
            "data_age_minutes": None,
            "sample_count": 0,
            "reasons": [
                "No pollution readings available"
            ]
        }

    latest = max(
        readings,
        key=lambda r: r["timestamp"]
    )

    measured_at = datetime.fromisoformat(
        latest["timestamp"].replace("Z", "+00:00")
    )

    age_minutes = max(
        0,
        (
            datetime.now(timezone.utc) - measured_at
        ).total_seconds() / 60
    )

    sample_count = len(readings)
    score = 100
    reasons = []

    if age_minutes > 180:
        score -= 40
        reasons.append(
            "Pollution data is stale"
        )
    elif age_minutes > 60:
        score -= 20
        reasons.append(
            "Pollution data is over one hour old"
        )

    if sample_count < 6:
        score -= 40
        reasons.append(
            "Limited historical pollution data"
        )
    elif sample_count < 24:
        score -= 20
        reasons.append(
            "Historical dataset is still growing"
        )

    if distance_km > 3:
        score -= 20
        reasons.append(
            "Monitoring station is over 3 km away"
        )
    elif distance_km > 1:
        score -= 10
        reasons.append(
            "Pollution is measured away from the ground"
        )

    # Unvalidated regional forecast scoring
    # limits confidence.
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
        return (
            "No upcoming two-hour practice window "
            "meets the available data and "
            "environmental screening requirements."
        )

    explanation = [
        "This window has the lowest combined score "
        "among the evaluated practice hours."
    ]

    if pm25 is not None:
        explanation.append(
            f"Latest measured PM2.5 is "
            f"{pm25:.1f} ug/m3."
        )

    explanation.extend([
        f"Average predicted PM2.5 is "
        f"{window['average_pm25']} ug/m3.",

        f"Peak predicted PM2.5 is "
        f"{window['peak_pm25']} ug/m3.",

        f"Minimum predicted visibility is "
        f"{window['minimum_visibility_km']} km.",

        f"Average forecast temperature is "
        f"{window['average_temperature']} degrees Celsius.",

        f"Average forecast wind speed is "
        f"{window['average_wind_kmh']} km/h.",

        f"Expected precipitation is "
        f"{window['precipitation_mm']} mm."
    ])

    if window["fog_detected"]:
        explanation.append(
            "Fog is forecast during this window."
        )
    else:
        explanation.append(
            "Fog is not forecast during this window."
        )

    explanation.append(
        f"Recommendation confidence is "
        f"{confidence['level']}."
    )

    explanation.extend(confidence["reasons"])

    explanation.append(
        "Pollution predictions are regional model "
        "estimates, not exact ground-level measurements. "
        "This recommendation does not guarantee "
        "safe outdoor practice."
    )

    return " ".join(explanation)