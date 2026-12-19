import requests

URL = "https://overpass.private.coffee/api/interpreter"

query = """
[out:json][timeout:20];
(
  nwr["sport"="cricket"](around:10000,18.5204,73.8567);
);
out center;
""".strip()

try:
    response = requests.get(
        URL,
        params={"data": query},
        headers={
            "User-Agent": "ClearAirWindow-Hackathon/2.0",
            "Accept": "application/json"
        },
        timeout=(5, 40)
    )

    print("HTTP Status:", response.status_code)
    print("Final URL:", response.url)
    print("Content-Type:", response.headers.get("Content-Type"))
    print("Response size:", len(response.content))
    print("Response preview:")
    print(response.text[:1000])

    response.raise_for_status()

    data = response.json()

    if data.get("remark"):
        raise RuntimeError(data["remark"])

    grounds = data["elements"]

    print("Grounds found:", len(grounds))

    for item in grounds:
        tags = item.get("tags", {})
        print(tags.get("name", "Unnamed cricket ground"))

except Exception as error:
    print("Discovery failed:", error)