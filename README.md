
# Clear Air Window

### Find a better place and time to play.

An intelligent, location-aware cricket practice planner that combines air quality forecasts, weather conditions and daylight availability to help players make better-informed outdoor practice decisions.

**Built for WinterHacks 2026 | Powered by AWS**

[![Live Demo](https://img.shields.io/badge/Live_Demo-Visit_Application-2563EB?style=for-the-badge)](https://clear-air-window-ttrfar.amplify.app)
![AWS](https://img.shields.io/badge/AWS-Serverless-FF9900?style=for-the-badge)
![React](https://img.shields.io/badge/React-Frontend-61DAFB?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge)

[![Quality Gate Status](https://sonarcloud.io/api/project_badges/measure?project=khushalcodess_clear-air-window&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=khushalcodess_clear-air-window)
[![Security Rating](https://sonarcloud.io/api/project_badges/measure?project=khushalcodess_clear-air-window&metric=security_rating)](https://sonarcloud.io/summary/new_code?id=khushalcodess_clear-air-window)
[![Reliability Rating](https://sonarcloud.io/api/project_badges/measure?project=khushalcodess_clear-air-window&metric=reliability_rating)](https://sonarcloud.io/summary/new_code?id=khushalcodess_clear-air-window)

---

## Overview

Clear Air Window helps cricket players, coaches and sports enthusiasts answer a practical question:

**Where and when should we practise cricket considering upcoming air quality and weather conditions?**

Instead of simply displaying environmental data, Clear Air Window transforms forecasts into actionable ground recommendations and two-hour daylight practice windows.

### Live Application

https://clear-air-window-ttrfar.amplify.app

---

## Problem Statement

Winter brings several challenges for outdoor sports in India:

- Elevated particulate matter concentrations.
- Morning fog and reduced visibility.
- Unpredictable weather conditions.
- Limited daylight hours.
- Difficulty comparing environmental conditions across cricket grounds.

Traditional weather and air quality applications provide useful information, but players must interpret that information themselves to plan practice sessions.

Clear Air Window bridges this gap by combining environmental forecasts with location-aware cricket ground discovery and an explainable recommendation engine.

## Our Solution

| Where to play | When to play | What to expect |
|---|---|---|
| Discover and compare cricket grounds. | Identify a preferred two-hour daylight window. | Understand predicted pollution, visibility, fog and weather conditions. |

---

## Application Screenshots

### Home Page

Search for a city, enter a specific cricket ground or use your current location.

![Clear Air Window Homepage](docs/screenshots/homepage.png)

### Ground Discovery and Recommendations

Discover cricket grounds and compare recommended practice windows.

![Ground Discovery](docs/screenshots/ground-discovery.png)

### Hourly Air Quality Forecast

Explore upcoming PM2.5 concentrations and understand the recommended practice period.

![Hourly Forecast](docs/screenshots/hourly-forecast.png)

### Mobile Experience

A responsive interface designed for planning practice on the go.

![Mobile View](docs/screenshots/mobile-view.png)

---

## Key Features

| Feature | Description |
|---|---|
| GPS Discovery | Find nearby cricket grounds using browser geolocation. |
| City Search | Discover and compare cricket grounds in a selected city. |
| Ground Search | Find a specific cricket ground by name and location. |
| Ground Ranking | Compare evaluated grounds using environmental conditions and distance. |
| Practice Window | Recommend a two-hour outdoor practice period. |
| Daylight Awareness | Use sunrise and sunset forecasts to avoid nighttime recommendations. |
| Air Quality Forecast | Display predicted average and peak PM2.5 concentrations. |
| Weather Intelligence | Evaluate fog, visibility, rainfall, temperature and wind. |
| Hourly Forecast | Visualize up to 48 hours of upcoming air quality forecasts. |
| Navigation | Open ground locations and directions in external mapping services. |
| Responsive Design | Support desktop and mobile devices. |
| Error Handling | Handle invalid searches, denied GPS permissions and unavailable services. |

---

## How It Works

```mermaid
flowchart TD
    A[User opens Clear Air Window] --> B{Choose search mode}
    B --> C[City search]
    B --> D[Specific ground search]
    B --> E[GPS discovery]
    C --> F[Discover cricket grounds]
    D --> F
    E --> F
    F --> G[Retrieve air quality and weather forecasts]
    G --> H[Evaluate daylight practice windows]
    H --> I[Score environmental conditions]
    I --> J[Rank evaluated grounds]
    J --> K[Display recommendations]
    K --> L[Explore hourly forecasts and directions]
```

## Recommendation Engine

Clear Air Window uses an explainable, rule-based recommendation algorithm.

### 1. Ground Discovery

Cricket grounds are identified using location search services and available geographic information.

The system supports three discovery modes:

- City-based discovery.
- Specific ground search.
- GPS-based nearby discovery.

### 2. Environmental Forecasts

For each evaluated ground, the backend retrieves available forecasts for:

- PM2.5 concentration.
- Visibility.
- Fog conditions.
- Temperature.
- Wind speed.
- Precipitation.
- Sunrise and sunset.

### 3. Practice Window Evaluation

Consecutive two-hour forecast windows are evaluated against daylight availability and environmental conditions.

Windows with certain unsuitable weather conditions, such as thunderstorms or severely reduced visibility, are excluded.

### 4. Environmental Scoring

The recommendation score combines predicted pollution and weather penalties.

```text
Environmental Score =
    Average Predicted PM2.5
    + Visibility Penalty
    + Fog Penalty
    + Rainfall Penalty
```

Lower scores represent comparatively preferable forecast conditions within the evaluated options.

Peak PM2.5 concentration is also considered when distinguishing candidate practice windows.

### 5. Ground Ranking

Evaluated grounds are ranked using environmental scores, visibility and distance.

Nearby grounds may receive similar forecasts because regional environmental models do not always distinguish conditions at individual cricket grounds.

### 6. Recommendation

The frontend presents:

- Recommended cricket ground.
- Preferred practice date and time.
- Average and peak predicted PM2.5.
- Expected weather conditions.
- Hourly forecast visualization.
- Forecast limitations and confidence information.

> Recommendations are comparative planning estimates, not medical advice or guarantees of safe outdoor activity.

---

## AWS Architecture

Clear Air Window uses a serverless AWS architecture to support frontend hosting, API processing, environmental data ingestion and caching.

```mermaid
flowchart TB
    USER["Users / Cricket Players"]

    subgraph FRONTEND["Frontend"]
        AMPLIFY["AWS Amplify"]
        REACT["React + Vite"]
        AMPLIFY --> REACT
    end

    subgraph AWS["AWS Serverless Backend"]
        API["Amazon API Gateway"]

        FIND["AWS Lambda - Ground Discovery"]
        REC["AWS Lambda - Recommendations"]
        HEALTH["AWS Lambda - Health Check"]
        INGEST["AWS Lambda - Data Ingestion"]

        CACHE[("DynamoDB Search Cache")]
        READINGS[("DynamoDB Air Quality Readings")]

        EVENT["Amazon EventBridge"]
        SSM["AWS Systems Manager Parameter Store"]

        API --> FIND
        API --> REC
        API --> HEALTH

        FIND --> CACHE
        REC --> READINGS

        EVENT --> INGEST
        INGEST --> SSM
        INGEST --> READINGS
    end

    subgraph EXTERNAL["External Data Providers"]
        OSM["OpenStreetMap / Nominatim"]
        METEO["Open-Meteo Forecast APIs"]
        OPENAQ["OpenAQ API"]
    end

    USER --> AMPLIFY
    REACT --> API
    FIND --> OSM
    FIND --> METEO
    REC --> METEO
    INGEST --> OPENAQ
```

### AWS Services Used

| AWS Service | Responsibility |
|---|---|
| AWS Amplify | Frontend hosting and continuous deployment. |
| Amazon API Gateway | Public HTTP API endpoints. |
| AWS Lambda | Ground discovery, ranking, recommendations and data ingestion. |
| Amazon DynamoDB | Monitoring readings and search caching. |
| Amazon EventBridge | Scheduled air quality data ingestion. |
| AWS Systems Manager Parameter Store | Server-side OpenAQ API key storage. |
| AWS SAM | Infrastructure as code and backend deployment. |

**Backend deployment region:** `ap-southeast-2`

### Why Serverless?

- No dedicated application server to maintain.
- Managed infrastructure.
- On-demand request processing.
- Independent backend functions.
- Scheduled environmental data collection.
- Pay-per-use infrastructure model.

---

## Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript |
| Styling | CSS, Manrope |
| Icons | Lucide React |
| Backend | Python 3.12 |
| Cloud | Amazon Web Services |
| Database | Amazon DynamoDB |
| Infrastructure | AWS SAM, CloudFormation |
| Air Quality | OpenAQ, Open-Meteo |
| Weather | Open-Meteo |
| Geographic Data | OpenStreetMap, Nominatim |
| Code Quality | ESLint, SonarQube Cloud |
| Version Control | Git, GitHub |

---

## API Reference

### Base URL

```text
https://fclp0middf.execute-api.ap-southeast-2.amazonaws.com
```

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Backend health check. |
| GET | `/find` | Unified ground discovery and ranking. |
| GET | `/search` | Location search. |
| GET | `/nearby` | Nearby ground discovery. |
| GET | `/compare-grounds` | Ground comparison. |
| GET | `/recommend` | Curated ground recommendation. |
| GET | `/recommend-location` | Coordinate-based recommendation. |
| GET | `/reverse-geocode` | Coordinate-to-location lookup. |

### Example Requests

**Health Check**

```http
GET /health
```

**City Search**

```http
GET /find?q=Pune
```

**Specific Ground Search**

```http
GET /find?q=Brabourne%20Stadium%20Mumbai%20Maharashtra
```

**GPS Discovery**

```http
GET /find?lat=21.17&lon=72.83
```

**Location Recommendation**

```http
GET /recommend-location?lat=21.17&lon=72.83
```

---

## Project Structure

```text
clear-air-window/
├── backend/
│   ├── src/
│   │   ├── health.py
│   │   ├── ingest.py
│   │   ├── forecast.py
│   │   ├── weather.py
│   │   ├── scoring.py
│   │   ├── confidence.py
│   │   ├── recommend.py
│   │   ├── recommend_location.py
│   │   ├── find_grounds.py
│   │   ├── ground_search.py
│   │   ├── ground_details.py
│   │   ├── ranking.py
│   │   ├── search_cache.py
│   │   └── grounds.json
│   ├── template.yaml
│   └── samconfig.toml
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── api.js
│   │   ├── find.js
│   │   ├── nearby.js
│   │   └── location.js
│   └── package.json
├── docs/
│   └── screenshots/
├── sonar-project.properties
├── .gitignore
└── README.md
```

The structure above highlights the principal application files.

---

## Getting Started

### Prerequisites

- Git
- Node.js and npm
- Python 3.12
- AWS CLI
- AWS SAM CLI
- AWS account for backend deployment
- OpenAQ API key for monitoring data ingestion

### Clone the Repository

```bash
git clone https://github.com/khushalcodess/clear-air-window.git
cd clear-air-window
```

### Frontend Setup

```bash
cd frontend
npm ci
npm run dev
```

Open the local development URL displayed in the terminal.

### Environment Configuration

Create `frontend/.env.local` if a custom backend URL is required.

```env
VITE_API_URL=https://your-api-gateway-url
```

The application otherwise uses its configured deployed backend URL.

### Frontend Validation

```bash
npm run lint
npm run build
```

### Backend Setup

From the repository root:

```bash
cd backend
sam validate
sam build
```

Configure the OpenAQ API key in AWS Systems Manager Parameter Store as a SecureString:

```text
/clear-air-window/openaq-api-key
```

Deploy using AWS SAM:

```bash
sam deploy --guided --region ap-southeast-2
```

Never commit AWS credentials, API keys or private environment configuration files.

---

## Testing and Code Quality

The application was manually tested against the following scenarios:

| Test Scenario | Result |
|---|---|
| City search | Passed |
| Specific ground search | Passed |
| GPS discovery | Passed |
| GPS permission denial | Passed |
| Invalid location validation | Passed |
| State-only search validation | Passed |
| Ground ranking | Passed |
| Daylight-aware recommendations | Passed |
| Hourly forecast visualization | Passed |
| Refresh and smooth scrolling | Passed |
| Map and direction links | Passed |
| Mobile responsiveness | Passed |
| Offline error and recovery | Passed |

### Code Quality

- Frontend ESLint checks passed.
- Production build completed successfully.
- SonarQube Cloud Quality Gate passed.
- Reported frontend reliability and regex issues were corrected.
- Intentional public API access was documented and accepted as a hackathon-specific security risk.

Automated test coverage has not yet been established.

[View SonarQube Dashboard](https://sonarcloud.io/summary/new_code?id=khushalcodess_clear-air-window)

---

## Security and Privacy

The application includes the following configured protections:

- Restricted CORS origins.
- API Gateway request throttling.
- Scoped DynamoDB permissions.
- Server-side API key storage.
- Backend input validation.
- Browser-controlled geolocation permission.

Public API access is intentional for the hackathon demonstration and does not require user registration.

CORS and throttling do not replace authentication. Potential API abuse, infrastructure costs and location privacy remain known risks.

GPS-based discovery sends location information to the backend and uses external geographic services.

Additional security, privacy and provider-compliance reviews are required before broader production use.

---

## Impact

Clear Air Window aims to support better-informed decisions for:

- Cricket players.
- School and university sports teams.
- Coaches and practice coordinators.
- Cricket academies.
- Outdoor sports enthusiasts.

By combining environmental forecasts with ground discovery, the application reduces the effort required to compare practice locations and times.

Its main contribution is transforming environmental information into practical, explainable sports planning recommendations.

---

## Limitations

- Forecasts are regional model estimates rather than direct measurements at individual cricket grounds.
- Nearby grounds may share similar forecast values.
- Ground discovery depends on available geographic data.
- Ground accessibility and availability are not independently verified.
- Recommendations cover evaluated grounds rather than every possible ground.
- External service availability and rate limits may affect results.
- Public Nominatim discovery usage requires further provider-policy review.
- Environmental scoring is a heuristic and has not been medically validated.

Clear Air Window does not guarantee safe outdoor activity. Users should consider actual environmental conditions and applicable health guidance before playing.

---

## Future Scope

- Improved cricket ground discovery infrastructure.
- Expanded and verified ground coverage.
- Additional local air quality monitoring stations.
- Improved forecast calibration.
- Automated regression testing.
- Enhanced production security and privacy controls.
- Personalized practice preferences.
- Support for additional outdoor sports.

---

## Data Sources and Attribution

Clear Air Window uses publicly available environmental and geographic data services.

| Provider | Usage |
|---|---|
| [Open-Meteo](https://open-meteo.com/) | Air quality and weather forecasts. |
| [OpenAQ](https://openaq.org/) | Air quality monitoring data. |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Geographic and cricket ground information. |
| [Nominatim](https://nominatim.org/) | Geographic search and geocoding. |

Geographic data © OpenStreetMap contributors.

---

## AI Tools Disclosure

ChatGPT and Claude were used during development for project planning, implementation assistance, debugging, code review, interface refinement and documentation.

---

## Hackathon

| Detail | Information |
|---|---|
| Event | WinterHacks 2026 |
| Project | Clear Air Window |
| Development Period | December 17–20, 2026 |
| Developer | Khushal Patil |
| Cloud Platform | Amazon Web Services |
| Repository | [khushalcodess/clear-air-window](https://github.com/khushalcodess/clear-air-window) |
| Live Demo | [Clear Air Window](https://clear-air-window-ttrfar.amplify.app) |

---

<div align="center">

### Clear Air Window

**Better-informed practice. Better planning.**

Built with React, Python and AWS.

[Live Application](https://clear-air-window-ttrfar.amplify.app) · [GitHub Repository](https://github.com/khushalcodess/clear-air-window)

</div>
