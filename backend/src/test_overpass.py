import requests
import json

url = "https://overpass-api.de/api/interpreter"

query = """
[out:json][timeout:20];
(
  nwr["sport"="cricket"](around:10000,21.1563012,72.78647395);
);
out center;
""".strip()

headers = {
    "User-Agent": "ClearAirWindow-Hackathon/1.0",
    "Accept": "application/json"
}

try:
    response = requests.get(
        url,
        params={"data": query},
        headers=headers,
        timeout=40
    )

    print("HTTP Status:", response.status_code)
    print("Content-Type:", response.headers.get("Content-Type"))

    if response.status_code == 200:
        data = response.json()

        print("Grounds found:", len(data.get("elements", [])))
        print(json.dumps(data, indent=2))

    else:
        print("Server response:", response.text[:1000])

except requests.RequestException as error:
    print("Request failed:", error)

except ValueError as error:
    print("Invalid JSON:", error)