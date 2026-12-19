# Clear Air Window: writeup

## The problem

In winter, people who play outdoor cricket in Indian cities cannot easily tell which nearby ground and which hours are better for practice. Air-quality apps show a city-wide reading for right now. They do not compare grounds, and they do not look ahead at fog, visibility and rain together with PM2.5. A captain ends up guessing, and players train in poor air or fog.

## What we built

Clear Air Window finds cricket grounds and recommends the best two-hour practice window in the next 48 hours. There are three ways to search from one page: tap "Use my current location" to get the best three grounds within 10 km, type a city to get the best four grounds around it, or type a ground name with its city and state to get that specific ground with its address.

For every ground, the app fetches hourly PM2.5 and weather forecasts, scores each two-hour window inside daylight (using sunrise and sunset) with PM2.5 plus penalties for low visibility, fog and rain, excluding thunderstorms, and shows the winner with visibility, fog, temperature, rainfall, wind, distance and a Directions button. A 48-hour PM2.5 chart is shown for the selected ground.

We are open about limits. Forecasts are regional model estimates, so grounds in one city often score the same and are then ranked by distance. Ground data comes from OpenStreetMap and may be incomplete. The app never claims a ground is safe.

## Where AWS fits

- **AWS Lambda** runs all backend logic: ground discovery, forecast scoring, ranking and ingestion.
- **Amazon API Gateway** exposes the HTTP API used by the web app.
- **Amazon DynamoDB** stores OpenAQ readings, a 24-hour search cache and a shared rate limiter that keeps us within the Nominatim usage policy.
- **Amazon EventBridge** triggers ingestion of measured PM2.5 every 30 minutes.
- **AWS Systems Manager Parameter Store** keeps the OpenAQ API key as a SecureString.
- **AWS Amplify** hosts the React frontend.
- **AWS SAM / CloudFormation** deploys the whole backend as code, with least-privilege IAM per function. API Gateway has CORS and throttling configured.

## Data and credits

Open-Meteo (air quality and weather forecasts), OpenAQ (measured PM2.5) and OpenStreetMap contributors (ground data, ODbL). AI assistants (ChatGPT and Claude) were used during development for planning and code help.

**Repository:** https://github.com/khushalcodess/clear-air-window
**Live app:** https://clear-air-window-ttrfar.amplify.app
**Demo video:** `<ADD YOUTUBE URL>`
