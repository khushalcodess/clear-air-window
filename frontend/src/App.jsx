import { useState, useRef, useEffect } from "react";
import {
  Wind, Search, LocateFixed, MapPin,
  Trophy, Eye, CloudFog, CalendarDays,
  Thermometer, CloudRain, Shield,
  AlertCircle, Navigation, RefreshCw
} from "lucide-react";

import { getLocationRecommendation } from "./api";
import { findGrounds } from "./find";
import { getCurrentLocation } from "./location";

import "./App.css";

const IST = "Asia/Kolkata";

const formatTime = (value) =>
  new Date(value).toLocaleTimeString("en-IN", {
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
    timeZone: IST
  });

const formatDate = (value) =>
  new Date(value).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: IST
  });

const shortDate = (value) =>
  new Date(value).toLocaleDateString("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
    timeZone: IST
  });

const dateKey = (value) =>
  new Date(value).toLocaleDateString("en-CA", { timeZone: IST });

// "Today · Sat, 19 Dec" / "Tomorrow · Sun, 20 Dec" / "Mon, 21 Dec"
function dayLabel(value) {
  const key = dateKey(value);

  if (key === dateKey(Date.now())) {
    return `Today · ${shortDate(value)}`;
  }

  if (key === dateKey(Date.now() + 24 * 60 * 60 * 1000)) {
    return `Tomorrow · ${shortDate(value)}`;
  }

  return shortDate(value);
}

const ACCESS_LABELS = {
  yes: "Public access",
  permissive: "Public access",
  customers: "Customers only",
  private: "Private",
  permit: "Permit required",
  no: "No public access"
};

const DISTANCE_FROM = {
  gps: "from you",
  city: "from city centre"
};

const DISTANCE_TILE = {
  gps: "Distance from you",
  city: "Distance from centre"
};

function directionsUrl(ground) {
  return (
    ground.directions_url ||
    "https://www.google.com/maps/dir/?api=1&destination=" +
      `${ground.latitude},${ground.longitude}`
  );
}

function Metric({ icon: Icon, label, value }) {
  return (
    <div className="metric-tile">
      <Icon />
      <span className="muted">{label}</span>
      <strong>{value ?? "Unavailable"}</strong>
    </div>
  );
}

function ForecastChart({ forecast }) {
  const points = (forecast || []).filter(
    (item) => Number.isFinite(item.pm25)
  );

  if (points.length < 2) {
    return (
      <div className="timeline-empty">
        Hourly forecast unavailable.
      </div>
    );
  }

  const max = Math.max(10, ...points.map(p => p.pm25));
  const width = 700;
  const height = 180;

  const coordinates = points.map((p, i) => {
    const x = 35 + i * 645 / (points.length - 1);
    const y = 150 - p.pm25 / max * 125;
    return `${x},${y}`;
  }).join(" ");

  return (
    <div className="forecast-chart">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="Hourly predicted PM2.5 concentration"
      >
        {[0, 0.25, 0.5, 0.75, 1].map(fraction => {
          const y = 150 - fraction * 125;

          return (
            <g key={fraction}>
              <line
                x1="35" y1={y}
                x2="680" y2={y}
                stroke="var(--border)"
              />
              <text x="2" y={y + 4} fontSize="10">
                {Math.round(max * fraction)}
              </text>
            </g>
          );
        })}

        <polyline
          points={coordinates}
          fill="none"
          stroke="var(--accent)"
          strokeWidth="2.5"
          strokeLinejoin="round"
        />
      </svg>

      <div className="timeline-footer">
        <span className="muted">
          {formatDate(points[0].timestamp)} ·{" "}
          {formatTime(points[0].timestamp)}
        </span>
        <span className="muted">
          {formatDate(points.at(-1).timestamp)} ·{" "}
          {formatTime(points.at(-1).timestamp)}
        </span>
      </div>
    </div>
  );
}

function GroundCard({ ground, mode, selected, onSelect }) {
  const w = ground.recommended_window;
  const accessLabel = ACCESS_LABELS[ground.access];
  const hasDistance = Number.isFinite(ground.distance_km);
  const curated = ground.source === "Local ground directory";

  return (
    <article
      className={`card ground-card ${selected ? "selected" : ""}`}
    >
      <div className="ground-card-header">
        <span className="rank-number">{ground.rank ?? "—"}</span>

        <div className="ground-card-title">
          <h3>{ground.name}</h3>

          <p className="ground-address">{ground.address}</p>

          <div className="ground-badges">
            {ground.recommended && (
              <span className="ground-badge best">
                {mode === "ground" ? "Selected ground" : "Best option"}
              </span>
            )}
            {hasDistance && (
              <span className="ground-badge">
                {ground.distance_km} km{" "}
                {DISTANCE_FROM[mode] || "away"}
              </span>
            )}
            {accessLabel && (
              <span className="ground-badge">{accessLabel}</span>
            )}
            <span className="ground-badge">
              {curated ? "Curated ground" : "OpenStreetMap"}
            </span>
            {w && (
              <span className="confidence-badge low">
                Forecast only · regional model
              </span>
            )}
          </div>
        </div>
      </div>

      {w ? (
        <>
          <div className="card-window">
            <div>
              <span className="label icon-label">
                <CalendarDays />
                Best 2-hour window
              </span>
              <span className="window-day">{dayLabel(w.start)}</span>
              <strong className="window-range">
                {formatTime(w.start)} – {formatTime(w.end)}
              </strong>
            </div>

            <div>
              <span className="label">Predicted PM2.5 (avg)</span>
              <strong className="pm-value">
                {w.average_pm25}
                <small> µg/m³</small>
              </strong>
              <span className="muted">Peak {w.peak_pm25} µg/m³</span>
            </div>
          </div>

          <div className="metrics-grid">
            <Metric
              icon={Eye}
              label="Minimum visibility"
              value={`${w.minimum_visibility_km} km`}
            />
            <Metric
              icon={CloudFog}
              label="Fog forecast"
              value={w.fog_detected === true ? "Fog expected"
  : w.fog_detected === false
    ? "No fog expected"
    : "Unavailable"}
            />
            <Metric
              icon={Thermometer}
              label="Temperature"
              value={`${w.average_temperature}°C`}
            />
            <Metric
              icon={CloudRain}
              label="Rainfall"
              value={`${w.precipitation_mm} mm`}
            />
            <Metric
              icon={Wind}
              label="Wind speed"
              value={`${w.average_wind_kmh} km/h`}
            />
            <Metric
              icon={MapPin}
              label={DISTANCE_TILE[mode] || "Straight-line distance"}
              value={hasDistance ? `${ground.distance_km} km` : null}
            />
          </div>
        </>
      ) : (
        <p className="muted">
          No suitable practice window or forecast is available
          for this ground right now.
        </p>
      )}

      <div className="location-actions">
        <a
          className="primary-button"
          href={directionsUrl(ground)}
          target="_blank"
          rel="noreferrer"
        >
          <Navigation /> Directions
        </a>

        {ground.map_url && (
          <a
            className="secondary-button"
            href={ground.map_url}
            target="_blank"
            rel="noreferrer"
          >
            <MapPin /> View on map
          </a>
        )}

        {w && (
          <button
            type="button"
            className="secondary-button"
            onClick={() => onSelect(ground)}
            aria-pressed={selected}
          >
            {selected ? "Go to hourly forecast" : "Show hourly forecast"}
          </button>
        )}
      </div>
    </article>
  );
}

function App() {
  const [query, setQuery] = useState("");
  const [result, setResult] = useState(null);
  const [selected, setSelected] = useState(null);
  const [forecast, setForecast] = useState([]);
  const [loading, setLoading] = useState(false);
  const [gpsLoading, setGpsLoading] = useState(false);
  const [chartLoading, setChartLoading] = useState(false);
  const [error, setError] = useState("");
  const [chartError, setChartError] = useState("");

  const lastRequest = useRef(null);
  const requestRef = useRef(null);
  const chartRef = useRef(null);
  const forecastSectionRef = useRef(null);
  const [scrollRequest, setScrollRequest] = useState(0);

  useEffect(() => {
    if (!scrollRequest) return;
    forecastSectionRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "start"
    });
  }, [scrollRequest]);

  useEffect(() => {
    return () => {
      requestRef.current?.abort();
      chartRef.current?.abort();
    };
  }, []);

  function beginRequest() {
    requestRef.current?.abort();
    chartRef.current?.abort();

    const controller = new AbortController();
    requestRef.current = controller;

    setError("");
    setLoading(true);
    setResult(null);
    setSelected(null);
    setForecast([]);
    setChartLoading(false);
    setChartError("");

    return controller;
  }

  async function selectGround(ground) {
    chartRef.current?.abort();

    setSelected(ground);
    setForecast([]);
    setChartError("");

    if (!ground) {
      setChartLoading(false);
      return;
    }

    const controller = new AbortController();
    chartRef.current = controller;

    setChartLoading(true);

    try {
      const data = await getLocationRecommendation(
        ground.latitude,
        ground.longitude,
        ground.name,
        controller.signal
      );

      if (!controller.signal.aborted) {
        setForecast(data.hourly_forecast || []);
      }
    } catch (err) {
      if (err.name !== "AbortError") {
        setChartError("Hourly forecast unavailable.");
      }
    } finally {
      if (!controller.signal.aborted) {
        setChartLoading(false);
      }
    }
  }

function handleForecastClick(ground) {
  if (selected?.ground_id !== ground.ground_id || chartError) {
    void selectGround(ground).catch(() => {
      setChartError("Hourly forecast unavailable.");
    });
  }

  setScrollRequest(value => value + 1);
}

  async function runFind(request) {
    const controller = beginRequest();
    lastRequest.current = request;

    try {
      const data = await findGrounds(request, controller.signal);

      if (controller.signal.aborted) return;

      setResult(data);

      const first = data.best_ground || data.results[0];

if (first) {
  void selectGround(first).catch(() => {
    setChartError("Hourly forecast unavailable.");
  });
}
    } catch (err) {
      if (err.name !== "AbortError") {
        setError(err.message);
      }
    } finally {
      if (!controller.signal.aborted) {
        setLoading(false);
      }
    }
  }

  function handleSearch(event) {
    event.preventDefault();

    const text = query.trim();

    if (text.length < 2) {
      setError("Enter a city, or a ground name with its city.");
      return;
    }

    void runFind({ query: text }).catch(() => {
      setError("Unable to find cricket grounds. Please try again.");
    });
  }

  async function handleGPS() {
    setGpsLoading(true);
    setError("");

    try {
      const location = await getCurrentLocation();
      setGpsLoading(false);

      await runFind({
  latitude: location.latitude,
  longitude: location.longitude
});
    } catch (err) {
      setGpsLoading(false);
      setError(err.message);
    }
  }

  const results = result?.results || [];

  const evaluated = results.filter(g => g.recommended_window);

  const similarConditions =
    evaluated.length > 1 &&
    evaluated.every(
      g => Math.round(g.score) === Math.round(evaluated[0].score)
    );

  const heading =
    result?.mode === "gps"
      ? "Near your location"
      : result?.mode === "city"
        ? `Grounds near ${result.query}`
        : "Ground search";

  const extraWarnings = (result?.warnings || []).filter(
    text => !text.startsWith("Nearby grounds share")
  );

  const bestWindow = result?.best_ground?.recommended_window;

  const isGroundMode = result?.mode === "ground";

  const radiusFrom =
    result?.mode === "gps" ? "you" : "the city centre";

  return (
    <div className="app">
      <header className="page-header">
        <div className="page-width header-inner">
          <div className="brand">
            <div className="brand-icon">
              <Wind />
            </div>
            <div className="brand-copy">
              <h1>Clear Air Window</h1>
              <p>Find a better place and time to play.</p>
            </div>
          </div>

          <span className="live-pill">
            <span className="status-dot" />
            API-powered forecasts
          </span>
        </div>
      </header>

      <main className="page-width dashboard">
        <section className="card search-card">
          <div className="section-heading">
            <div>
              <p className="label">Plan your practice</p>
              <h2>Find cricket grounds</h2>
            </div>
          </div>

          <form onSubmit={handleSearch}>
            <div className="search-controls">
              <label className="search-field">
                <Search />
                <input
                  value={query}
                  onChange={e => setQuery(e.target.value)}
                  placeholder="City, or ground + city + state"
                  aria-label="City, or ground name with city and state"
                  required
                />
              </label>

              <button
  type="submit"
  className="primary-button"
  disabled={loading || gpsLoading}
>
                <Search />
                {loading ? "Searching..." : "Find grounds"}
              </button>

              <button
                type="button"
                className="secondary-button"
                onClick={() => {
                  void handleGPS().catch(() => {
                    setGpsLoading(false);
                    setError("Unable to detect your location.");
                  });
                }}
                disabled={gpsLoading || loading}
              >
                <LocateFixed />
                {gpsLoading
                  ? "Locating..."
                  : "Use my current location"}
              </button>
            </div>
          </form>

          <p className="search-hint">
            Try “Pune” for the best grounds in a city, or
            “Brabourne Stadium Mumbai Maharashtra” for one ground.
          </p>

        </section>

        {error && (
          <div className="warning-banner" role="alert">
            <AlertCircle />
            <p>{error}</p>
          </div>
        )}

        {loading && (
          <section className="card error-state" role="status">
            <RefreshCw />
            <h2>Finding cricket grounds</h2>
            <p className="muted">
              Comparing weather and air quality forecasts.
              A first search in a new area can take
              up to 15 seconds.
            </p>
          </section>
        )}

        {!result && !loading && !error && (
          <section className="card timeline-empty">
            <MapPin />
            <h2>Where are you playing?</h2>
            <p className="muted">
              Use your current location, or search a city or a
              specific ground to see the best place and time.
            </p>
          </section>
        )}

        {result && (
          <section className="results">
            <div className="section-heading">
              <div>
                <p className="label">{heading}</p>
                <h2>
                  {isGroundMode
                    ? "Ground details"
                    : "Best cricket grounds"}
                </h2>
                <p className="muted">
                  {results.length} shown ·{" "}
                  {result.discovered_count} found
                  {result.radius_km
                    ? ` within ${result.radius_km} km of ${radiusFrom}`
                    : ""}
                </p>
              </div>

<button
  type="button"
  className="secondary-button"
  onClick={() => {
    if (lastRequest.current) {
      void runFind(lastRequest.current).catch(() => {
        setError("Unable to refresh. Please try again.");
      });
    }
  }}
>
  <RefreshCw /> Refresh
</button>
            </div>

            {!isGroundMode && result.best_ground && bestWindow && (
              <section className="card best-summary">
                <Trophy />
                <div>
                  <p className="label">Best estimated option</p>
                  <h2>{result.best_ground.name}</h2>
                  <p className="muted">
                    {dayLabel(bestWindow.start)} ·{" "}
                    {formatTime(bestWindow.start)} –{" "}
                    {formatTime(bestWindow.end)} · Predicted
                    PM2.5 {bestWindow.average_pm25} µg/m³
                  </p>
                </div>
              </section>
            )}

            {similarConditions && (
              <div className="hero-note">
                <Shield />
                Conditions are similar across these grounds, so
                they are sorted by distance. The practice window
                matters more than the ground.
              </div>
            )}

            {results.length > 0 ? (
              <div className="ground-cards">
                {results.map(ground => (
                  <GroundCard
                    key={ground.ground_id}
                    ground={ground}
                    mode={result.mode}
                    selected={
                      selected?.ground_id === ground.ground_id
                    }
                    onSelect={handleForecastClick}
                  />
                ))}
              </div>
            ) : (
              <section className="card timeline-empty">
                <MapPin />
                <h2>No mapped cricket grounds found</h2>
                <p className="muted">
                  Try a nearby city name, or search a ground by
                  name with its city and state.
                </p>
              </section>
            )}

            {selected && selected.recommended_window && (
              <section
                className="card timeline-card"
                ref={forecastSectionRef}
                style={{ scrollMarginTop: "100px" }}
              >
                <div className="section-heading">
                  <div>
                    <h2>Hourly PM2.5 forecast</h2>
                    <p className="muted">
                      {selected.name} · Up to 48 hours · µg/m³
                    </p>
                  </div>
                  <span className="confidence-badge low">
                    Forecast only
                  </span>
                </div>

                {chartLoading ? (
                  <div className="timeline-empty">
                    Loading forecast...
                  </div>
                ) : chartError ? (
                  <div className="timeline-empty">
                    {chartError}
                  </div>
                ) : (
                  <ForecastChart forecast={forecast} />
                )}
              </section>
            )}

            <div className="disclaimer">
              <AlertCircle />
              <div>
                <p>{result.disclaimer}</p>
                {extraWarnings.map(text => (
                  <p key={text}>{text}</p>
                ))}
                <p>
                  Forecasts are regional model estimates, not
                  ground-level measurements. Check actual
                  conditions before playing.
                </p>
              </div>
            </div>
          </section>
        )}
      </main>

      <footer className="page-footer">
        <div className="page-width">
          Clear Air Window · WinterHacks 2026
          <br />
          Powered by AWS and Open-Meteo ·{" "}
          <a href="https://www.openstreetmap.org/copyright">
            © OpenStreetMap contributors
          </a>
        </div>
      </footer>
    </div>
  );
}

export default App;