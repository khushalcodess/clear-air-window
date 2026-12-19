# Testing

Clear Air Window was tested manually against the deployed application and the live API. Automated test coverage has **not** been established yet, and this document does not claim it.

## Static checks

| Check | Command or tool | Status |
|---|---|---|
| Frontend lint | `npm run lint` in `frontend/` | Run before deployment |
| Production build | `npm run build` in `frontend/` | Run before deployment |
| SAM template validation | `sam validate` in `backend/` | Run before deployment |
| Static analysis | SonarQube Cloud | Reported security and reliability issues reviewed and addressed |

## Manual tests on the deployed application

| Scenario | How to repeat it | Expected result |
|---|---|---|
| City search | Search `Pune` | The best four grounds around the city, each with a window and directions |
| Specific ground search | Search `Brabourne Stadium Mumbai Maharashtra` | That ground with its address and forecast, labelled *Selected ground* |
| GPS discovery | Tap **Use my current location** and allow access | The best three grounds within 10 km, with distances from you |
| Ground ranking | Compare the order on any result | Equal scores are sorted by distance, and the interface says so |
| Hourly forecast | Tap **Show hourly forecast** on a card | The page scrolls to a PM2.5 chart for that ground |
| Validation | Search a single letter, or only a state such as `Gujarat` | A clear message, no crash |
| Error handling | Search nonsense such as `zzzzqq` | A "not found" message |

These scenarios were exercised on the live site during development.

## API checks

```text
GET /find?q=Pune
GET /find?q=Surat
GET /find?lat=21.1664&lon=72.8641
GET /find?lat=51.5&lon=-0.1         -> 400, coordinates must be inside India
GET /find                           -> 400, text or coordinates required
GET /find?q=Gujarat                 -> 422, enter a city or a ground
```

Live results showed grounds discovered from OpenStreetMap and the curated Surat grounds merged in, sorted by distance, with a directions link on every result.

## Pre-submission checklist

Tick each item on the live site before submitting.

- [ ] Open the live URL in a private window with no stored data
- [ ] GPS works on a phone over HTTPS, and the denied-permission message appears when access is refused
- [ ] The layout is usable at phone width (about 390 px)
- [ ] **Directions** opens Google Maps with the right destination
- [ ] **View on map** opens the OpenStreetMap object where one exists
- [ ] The hourly chart renders for a city search and for a GPS search
- [ ] **Refresh** reloads the results
- [ ] Turn the network off, search, and confirm a readable error instead of a blank screen
- [ ] The footer shows the OpenStreetMap attribution
- [ ] The repository is public and contains no keys, credentials or `.env` files
- [ ] The demo video opens in a signed-out browser and runs under three minutes

## Known gaps

- No automated unit or integration tests.
- Not tested under heavy concurrent load. The shared Nominatim rate limiter means many simultaneous searches in new areas will queue.
- Ground discovery quality depends on OpenStreetMap coverage and was checked on a few cities only.
