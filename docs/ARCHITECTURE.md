# Architecture and design

This document explains how Clear Air Window works internally: the components, the request flow, the recommendation algorithm, the data stores, the security model and the design decisions behind them.

## 1. Overview

Clear Air Window is a serverless application. A React single-page app, hosted on AWS Amplify, calls an Amazon API Gateway HTTP API. Each endpoint is an AWS Lambda function written in Python 3.12. The functions read forecasts from Open-Meteo, discover cricket grounds through OpenStreetMap Nominatim, and use DynamoDB for caching, rate limiting and stored air-quality readings. The entire backend is defined in one AWS SAM template.

```mermaid
flowchart TB
    USER["Browser"] --> AMP["AWS Amplify<br/>React + Vite"]
    AMP -->|HTTPS| APIGW["API Gateway<br/>HTTP API"]
    APIGW --> FIND["find_grounds.handler"]
    APIGW --> RECLOC["recommend_location.handler"]
    APIGW --> REV["reverse_geocode.handler"]
    APIGW --> SEARCH["search.handler"]
    APIGW --> REC["recommend.handler"]
    APIGW --> LEGACY["nearby / compare_grounds / health"]
    FIND --> CACHE[("DynamoDB<br/>search cache + rate limiter")]
    FIND --> OSM["Nominatim"]
    FIND --> OM["Open-Meteo"]
    RECLOC --> OM
    REC --> READ[("DynamoDB<br/>readings")]
    EB["EventBridge<br/>rate 30 minutes"] --> ING["ingest.handler"]
    ING --> READ
    ING --> OAQ["OpenAQ"]
    SSM["SSM Parameter Store"] --> ING
```

## 2. Components

| Component | Location | Responsibility |
|---|---|---|
| Frontend | `frontend/src/` | Search page, ground cards, hourly chart. `find.js` calls `/find`, `api.js` calls `/recommend-location`, `location.js` wraps browser geolocation |
| `find_grounds.py` | `backend/src/` | The unified `/find` endpoint: validates input, picks the search mode, merges curated grounds, ranks and builds the response |
| `ground_search.py` | `backend/src/` | Nominatim access: place lookup, area discovery, filtering and de-duplication |
| `ground_details.py` | `backend/src/` | Formats a Nominatim result into a ground, computes distances (Haversine), builds directions links |
| `ranking.py` | `backend/src/` | Evaluates the nearest grounds in parallel and ranks them |
| `forecast.py`, `weather.py` | `backend/src/` | Retrieve hourly PM2.5 and weather from Open-Meteo |
| `scoring.py` | `backend/src/` | Finds the best two-hour window and its score |
| `confidence.py` | `backend/src/` | Confidence assessment for station-linked recommendations |
| `search_cache.py` | `backend/src/` | DynamoDB cache (24 hours) and the shared rate limiter |
| `ingest.py` | `backend/src/` | Scheduled OpenAQ ingestion into DynamoDB |
| `grounds.json` | `backend/src/` | Curated Surat grounds with linked monitoring stations |

## 3. The `/find` request flow

`/find` serves all three search modes. The caller sends either coordinates or text.

```mermaid
sequenceDiagram
    participant B as Browser
    participant L as Lambda /find
    participant D as DynamoDB
    participant N as Nominatim
    participant M as Open-Meteo

    B->>L: GET /find?q=Pune or ?lat=..&lon=..
    alt text query
        L->>D: cached lookup?
        D-->>L: miss
        L->>N: look up the text (rate-limited)
        N-->>L: up to 5 places
        Note over L: City or locality: use its centre.<br/>Specific place: use the matches directly.
    end
    L->>D: cached discovery for this area?
    D-->>L: miss
    L->>N: bounded area queries: cricket, stadium, pitch
    N-->>L: candidate grounds
    L->>D: store result, 24 hours
    Note over L: Filter to 10 km, merge curated grounds,<br/>keep the nearest 5
    par for each ground
        L->>M: PM2.5 forecast
        L->>M: weather forecast
    end
    Note over L: Score windows, rank, build response
    L-->>B: ranked grounds with windows
```

**Mode detection.** The text is looked up once. If the top match is a city or locality (a Nominatim *place* or *boundary*), the app searches around its centre. Anything more specific is treated as a ground name. A match as large as a state is rejected with a clear message.

**Result sizes.** GPS returns the best 3, city search the best 4, and ground search up to 3 matches. All use a 10 km radius where a radius applies.

## 4. Ground discovery

Public Overpass servers returned HTTP 502 errors, timeouts and invalid responses during development, so discovery does not depend on them. It uses Nominatim, with these safeguards.

- **Bounded area search.** Three queries (`cricket`, `stadium`, `pitch`) run inside a bounding box around the point. A result is kept only if it is tagged with the sport *cricket* or has *cricket* in its name.
- **De-duplication.** One real ground is often several OSM objects, for example a stadium and its pitches. Results with the same name within 150 metres are merged.
- **Rate limiter.** A single DynamoDB item acts as a shared lock so that all Lambda instances together stay below one Nominatim request per second. A request waits up to eight seconds for its turn instead of failing.
- **Cache.** Lookups and discovery results are cached for 24 hours. Discovery keys use coordinates rounded to two decimals (about 1 km). Incomplete runs, where a query failed, are not cached.
- **Honest labels.** Each ground carries its source (*OpenStreetMap* or *Local ground directory*), its OSM access tag when present, and a directions link.
- **Curated grounds.** The grounds in `grounds.json` are added when they are within range and not already found nearby (250 m).

Names are shown exactly as OpenStreetMap has them. The application does not invent or correct ground names.

## 5. Forecasts and the recommendation algorithm

### Inputs

For each evaluated ground, the backend requests from Open-Meteo, using the ground's own coordinates:

- hourly PM2.5, up to 48 hours ahead;
- visibility, weather code, temperature, wind speed and precipitation;
- sunrise and sunset, used to keep recommendations inside daylight.

### Window evaluation

1. Take every consecutive two-hour window inside daylight practice hours.
2. **Exclude** a window if it has forecast thunderstorms or severely reduced visibility.
3. **Score** the remaining windows:

   ```text
   score = average predicted PM2.5
         + visibility penalty
         + fog penalty
         + rainfall penalty
   ```

4. The window with the lowest score is the recommendation. Peak PM2.5 is reported, and is also used to separate close candidates.

The exact penalties live in [`backend/src/scoring.py`](../backend/src/scoring.py). They are project-defined heuristics, not medically validated safety thresholds.

### Ranking grounds

`ranking.py` takes the nearest five candidates and evaluates them in parallel. Grounds with a recommendation are sorted by:

1. the rounded score of their best window;
2. rounded minimum visibility (higher first);
3. distance (nearer first).

Rounding is deliberate. Nearby grounds sit in one forecast grid cell, so their scores are usually identical, and a 0.04 km difference in visibility must not beat a ground that is several kilometres closer. When all evaluated scores match, the interface says so.

Grounds whose forecast could not be fetched, or which have no suitable window, are listed after the ranked ones and labelled as unavailable.

### Confidence

Every recommendation includes a confidence object. Where no monitoring station is linked, as for all grounds found through OpenStreetMap, the confidence is **low**, the mode is **forecast_only**, and the reason is stated. Measured readings are never invented. Station-linked recommendations (`/recommend`) base confidence on station distance, how recent the measurement is, and the number of historical samples.

## 6. Data stores

| Table | Keys | Contents | Expiry |
|---|---|---|---|
| `clear-air-window-readings` | `sensor_id` (hash), `timestamp` (range) | PM2.5 readings from OpenAQ, with station and ingestion time | none |
| `clear-air-window-search-cache` | `cache_key` | Cached lookups and discoveries, and the rate-limit item | TTL on `expires_at`, 24 hours |

Both tables use on-demand billing. Cache keys are SHA-256 hashes of the normalised query.

## 7. Scheduled ingestion

An EventBridge rule invokes `ingest.handler` every 30 minutes. The function reads the OpenAQ key from Systems Manager Parameter Store (`/clear-air-window/openaq-api-key`), fetches the latest PM2.5 value for each configured station once even when several grounds share it, and stores it with the sensor ID, measurement time and ingestion time.

## 8. Security and privacy

| Area | Approach |
|---|---|
| Secrets | OpenAQ key in Parameter Store as a SecureString. Never in code, the repository or the browser |
| Permissions | Per-function IAM statements limited to the required DynamoDB actions and the one SSM parameter |
| Network edge | CORS restricted and API Gateway throttling configured. Current values are in the `Api` resource of `backend/template.yaml` |
| Input validation | Coordinates must be valid and inside India. Query length is checked. State-level places are rejected |
| Errors | Handlers return a generic message on unexpected failures and log details to CloudWatch |
| Privacy | No accounts and no stored user identity. Location is read only after a click and a browser permission prompt. Rounded coordinates appear only inside 24-hour cache keys |
| Static analysis | SonarQube Cloud. Reported security and reliability issues were reviewed and addressed |

**Known risks.** The API is public by design for the hackathon. Throttling and CORS are not authentication, so abuse and unexpected cost remain possible. A production version would add authentication or an API key plan, a web application firewall and cost alarms.

## 9. Deployment

- **Backend:** `sam build` and `sam deploy` from `backend/`, region `ap-southeast-2`. The runtime is Python 3.12, and the build must use the same interpreter version.
- **Frontend:** AWS Amplify builds and publishes the `frontend/` app from GitHub.
- **Configuration:** the frontend reads `VITE_API_URL` and falls back to the deployed API.

## 10. Design decisions and lessons

| Problem | Decision |
|---|---|
| A service control policy blocked S3 operations in `ap-south-1` | Deployed to `ap-southeast-2` instead of weakening organisation-level security |
| Overpass servers were unreliable | Moved discovery to Nominatim with caching and a shared rate limiter |
| The rate limiter failed when two calls arrived close together | The limiter now waits for its slot instead of failing |
| DynamoDB rejects Python floats | Rate-limit times use integer milliseconds |
| Lambda and local Python versions differed | Pinned the build to Python 3.12 |
| Grounds in a city share a forecast | Round scores, rank by distance on ties, and tell the user |
| No station is linked to most grounds | Label results *forecast only* with low confidence instead of inventing measurements |

## 11. Limitations

See the [README](../README.md#limitations). In short: regional forecasts, shared forecasts between nearby grounds, OpenStreetMap coverage, the Nominatim usage policy, and heuristic scoring.

## 12. Future scope

- A dedicated, verified cricket-ground directory beyond OpenStreetMap.
- More local air-quality stations and forecast calibration.
- Automated regression tests and a CI pipeline.
- Authentication and cost controls for broader public use.
- Personal preferences, and support for other outdoor sports.
