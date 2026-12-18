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