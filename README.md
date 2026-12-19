<div align="center">

# Clear Air Window

### Find a better place and time to play.

A location-aware cricket practice planner that turns air-quality and weather forecasts into a clear answer: **which ground, and which two hours.**

Built for **WinterHacks 2026** · Bharat Builds Tour, Event 03 · WeMakeDevs × AWS Builder Center

[![Live Demo](https://img.shields.io/badge/Live_Demo-Open_the_app-2563EB?style=for-the-badge)](https://clear-air-window-ttrfar.amplify.app)
![AWS](https://img.shields.io/badge/AWS-Serverless-FF9900?style=for-the-badge)
![React](https://img.shields.io/badge/React-Vite-61DAFB?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge)

[![Quality Gate Status](https://sonarcloud.io/api/project_badges/measure?project=khushalcodess_clear-air-window&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=khushalcodess_clear-air-window)

[**Live app**](https://clear-air-window-ttrfar.amplify.app) · [**Demo video**](https://youtu.be/REPLACE_WITH_VIDEO_ID) · [**Architecture**](docs/ARCHITECTURE.md) · [**Testing**](docs/TESTING.md)

</div>

---

## Contents

1. [The problem](#the-problem)
2. [What it does](#what-it-does)
3. [Screenshots](#screenshots)
4. [How the recommendation works](#how-the-recommendation-works)
5. [Architecture](#architecture)
6. [API](#api)
7. [Run it yourself](#run-it-yourself)
8. [Security and privacy](#security-and-privacy)
9. [Limitations](#limitations)
10. [Data sources and attribution](#data-sources-and-attribution)
11. [AI tools disclosure](#ai-tools-disclosure)
12. [Project details](#project-details)

---

## The problem

In winter, people who play outdoor cricket in Indian cities face a daily guess: is the air too polluted this morning, will fog cut visibility, is tomorrow better, and is another ground nearby any better? Air-quality apps show a city-wide reading for right now. They do not compare grounds, and they do not weigh PM2.5, fog, visibility and rain together over the next two days.

## What it does

Clear Air Window finds cricket grounds and recommends the best **two-hour daylight practice window** in the next 48 hours for each of them. One search page supports three modes:

| You do this | You get |
|---|---|
| Tap **Use my current location** | The best **3** grounds within 10 km of you |
| Type a **city**, for example `Pune` | The best **4** grounds around the city centre |
| Type a **ground, city and state**, for example `Brabourne Stadium Mumbai Maharashtra` | That specific ground, with its address and forecast |

Every ground card shows the recommended window, predicted average and peak PM2.5, minimum visibility, fog, temperature, rainfall, wind speed and distance. A **Directions** button opens the route in Google Maps, and a **Show hourly forecast** button scrolls to a 48-hour PM2.5 chart for that ground. The interface is responsive and handles denied location permission, invalid searches and unavailable services.

The app is open about what it does not know. Forecasts are regional model estimates, grounds in one city often share nearly the same forecast, and every result is labelled *Forecast only* unless a measuring station is linked. When grounds score the same, the app says so and sorts them by distance.

## Screenshots

| Home | Ground results |
|---|---|
| ![Home page](docs/screenshots/homepage.png) | ![Ground discovery](docs/screenshots/ground-discovery.png) |

| Hourly forecast | Mobile |
|---|---|
| ![Hourly forecast](docs/screenshots/hourly-forecast.png) | ![Mobile view](docs/screenshots/mobile-view.png) |

## How the recommendation works

```mermaid
flowchart TD
    A["User searches or taps GPS"] --> B["Find cricket grounds"]
    B --> C["Fetch PM2.5 and weather forecasts for each ground"]
    C --> D["Evaluate two-hour windows inside daylight"]
    D --> E["Exclude unsuitable windows"]
    E --> F["Score each remaining window"]
    F --> G["Rank grounds by their best window"]
    G --> H["Show best grounds, windows, directions and chart"]
```

1. **Discover grounds** through OpenStreetMap (Nominatim), plus a small curated list of Surat grounds.
2. **Fetch forecasts** from Open-Meteo for each ground's coordinates: hourly PM2.5, visibility, fog, temperature, wind, precipitation, and sunrise and sunset.
3. **Evaluate every consecutive two-hour window** that falls inside daylight. Windows with forecast thunderstorms or severely reduced visibility are excluded.
4. **Score** each window. Lower is better.

   ```text
   Score = average predicted PM2.5
         + visibility penalty
         + fog penalty
         + rainfall penalty
   ```
5. **Rank** grounds by the score of their best window, then by visibility, then by distance. Scores are rounded first so that negligible differences cannot outweigh distance.
6. **Explain** the result: confidence level, forecast limitations and a disclaimer are returned with every recommendation.

The scoring rules are **project-defined heuristics, not medically validated safety thresholds**. The app compares evaluated options; it never claims that outdoor activity is safe. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for details.

## Architecture

```mermaid
flowchart TB
    USER["Players and coaches"] --> AMP["AWS Amplify<br/>React + Vite frontend"]
    AMP -->|HTTPS| APIGW["Amazon API Gateway<br/>HTTP API"]

    subgraph BACKEND["AWS serverless backend, ap-southeast-2"]
        APIGW --> FIND["Lambda: /find"]
        APIGW --> RECLOC["Lambda: /recommend-location"]
        APIGW --> OTHER["Lambda: /search /recommend<br/>/reverse-geocode /nearby /compare-grounds /health"]
        FIND --> CACHE[("DynamoDB<br/>search cache + rate limiter")]
        EB["Amazon EventBridge<br/>every 30 minutes"] --> ING["Lambda: ingest"]
        ING --> READ[("DynamoDB<br/>air-quality readings")]
        SSM["Systems Manager<br/>Parameter Store"] --> ING
    end

    FIND --> OSM["OpenStreetMap Nominatim"]
    FIND --> OM["Open-Meteo<br/>air quality + weather"]
    RECLOC --> OM
    ING --> OAQ["OpenAQ"]
```

| AWS service | Role in the project |
|---|---|
| **AWS Lambda** (Python 3.12) | Ground discovery, forecast scoring, ranking, recommendations and ingestion |
| **Amazon API Gateway** (HTTP API) | Public HTTPS endpoints with CORS and throttling |
| **Amazon DynamoDB** | Measured readings, a 24-hour search cache and a shared rate limiter |
| **Amazon EventBridge** | Triggers OpenAQ ingestion every 30 minutes |
| **AWS Systems Manager Parameter Store** | Holds the OpenAQ API key as a SecureString |
| **AWS Amplify** | Frontend hosting and deployment |
| **Amazon CloudWatch** | Logs and troubleshooting |
| **AWS SAM / CloudFormation** | The whole backend is infrastructure as code |
| **IAM** | Scoped permissions per function |

## API

Base URL: `https://fclp0middf.execute-api.ap-southeast-2.amazonaws.com`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/find?lat=..&lon=..` | Best grounds near a GPS position |
| GET | `/find?q=..` | City search or specific ground search (detected automatically) |
| GET | `/recommend-location?lat=..&lon=..` | Forecast and best window for any coordinates, including the hourly series |
| GET | `/search?q=..` | Location search |
| GET | `/reverse-geocode?lat=..&lon=..` | City and state for a position |
| GET | `/recommend?ground_id=..` | Curated ground with a linked monitoring station |
| GET | `/nearby`, `/compare-grounds` | Earlier discovery and comparison endpoints, kept for compatibility |
| GET | `/health` | Health check |

```http
GET /find?q=Pune
GET /find?q=Brabourne%20Stadium%20Mumbai%20Maharashtra
GET /find?lat=21.1664&lon=72.8641
```

Abridged response of `/find` (GPS, Surat):

```json
{
  "ok": true,
  "mode": "gps",
  "radius_km": 10,
  "discovered_count": 7,
  "best_ground": { "name": "Katargam Cricket Ground", "distance_km": 7.27, "rank": 1 },
  "results": [
    {
      "name": "Katargam Cricket Ground",
      "distance_km": 7.27,
      "directions_url": "https://www.google.com/maps/dir/?api=1&destination=21.2267071,72.83690861",
      "recommended_window": {
        "start": "2026-12-20T06:00:00+05:30",
        "end": "2026-12-20T08:00:00+05:30",
        "average_pm25": 33.8,
        "minimum_visibility_km": 10.94,
        "fog_detected": false
      },
      "confidence": { "level": "low", "mode": "forecast_only" }
    }
  ],
  "warnings": ["Search coverage depends on OpenStreetMap and may be incomplete."],
  "attribution": "© OpenStreetMap contributors"
}
```

## Run it yourself

**Requirements:** Git, Node.js and npm, Python 3.12, AWS CLI, AWS SAM CLI, an AWS account, and an OpenAQ API key.

```bash
git clone https://github.com/khushalcodess/clear-air-window.git
cd clear-air-window
```

### Backend

```bash
# Store the OpenAQ key as a SecureString. Never commit keys.
aws ssm put-parameter --name /clear-air-window/openaq-api-key \
  --type SecureString --value "<YOUR_KEY>" --region ap-southeast-2

cd backend
sam validate
sam build
sam deploy --guided --region ap-southeast-2
```

Python 3.12 must be the interpreter used for `sam build`, because Lambda runs 3.12.

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

To point the app at your own backend, create `frontend/.env.local`:

```env
VITE_API_URL=https://<your-api-id>.execute-api.ap-southeast-2.amazonaws.com
```

Checks before deploying:

```bash
npm run lint
npm run build
```

## Security and privacy

- **CORS** is restricted, and **API Gateway throttling** is configured. The current values are in the `Api` resource of [`backend/template.yaml`](backend/template.yaml).
- **Least privilege:** each function has only the DynamoDB and SSM permissions it needs.
- **Secrets** live in Systems Manager Parameter Store and are never sent to the browser or committed.
- **Input validation** runs on every endpoint: coordinate ranges, query length, and rejection of state-level searches.
- **Location** is read only when you tap the GPS button, and the browser asks for permission first. The app has no accounts and stores no user identity. Coordinates are rounded to about 1 km and used only inside cache keys that expire after 24 hours. Coordinates are also sent to Open-Meteo to get forecasts, and an area derived from them is sent to Nominatim to find grounds.
- **Known risk:** the API is public on purpose, so judges and players can use it without signing in. CORS and throttling reduce but do not remove the chance of abuse or unexpected AWS cost.

SonarQube Cloud is used for static analysis. Reported security and reliability issues were reviewed and addressed without changing the core business logic.

## Limitations

- **Forecasts are regional model estimates**, not measurements at the pitch. Only some curated Surat grounds have a linked OpenAQ station, and even that station is a few kilometres away.
- **Grounds in one city often share almost the same forecast**, because the models work on grids several kilometres wide. The app says so and ranks by distance when scores match. The practice window is the more useful output.
- **Ground discovery depends on OpenStreetMap.** Unmapped or unnamed grounds will not appear, and some results may be playgrounds or paid box-cricket venues. Public access is shown only when OSM records it, and is otherwise unverified.
- **Nominatim is a free public service** with a strict usage policy. The app rate-limits and caches its requests, but it is built for a demonstration, not for heavy public traffic.
- **Scoring is a heuristic**, not health guidance.
- Automated test coverage has not been established yet. See [docs/TESTING.md](docs/TESTING.md).

Clear Air Window does not guarantee safe outdoor activity. Check actual conditions and follow health guidance before playing.

## Data sources and attribution

| Provider | Used for |
|---|---|
| [Open-Meteo](https://open-meteo.com/) | Air-quality and weather forecasts, sunrise and sunset |
| [OpenAQ](https://openaq.org/) | Measured air quality at monitoring stations |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) and [Nominatim](https://nominatim.org/) | Cricket ground names, addresses and coordinates |

Map data © OpenStreetMap contributors, available under the [Open Database License](https://opendatacommons.org/licenses/odbl/).

## AI tools disclosure

ChatGPT and Claude were used during development for planning, implementation help, debugging, code review, interface refinement and documentation. The project was run, tested, deployed and integrated by the developer, who made the product and architecture decisions.

## Project details

| | |
|---|---|
| **Event** | WinterHacks 2026, December 17–20, 2026 |
| **Developer** | Khushal Patil |
| **Repository** | [khushalcodess/clear-air-window](https://github.com/khushalcodess/clear-air-window) |
| **Live app** | [clear-air-window-ttrfar.amplify.app](https://clear-air-window-ttrfar.amplify.app) |
| **Backend region** | `ap-southeast-2` (Sydney) |
| **License** | MIT, see [LICENSE](LICENSE) |

<div align="center">

**Better-informed practice. Better planning.**

</div>
