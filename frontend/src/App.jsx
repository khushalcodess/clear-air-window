import { useEffect, useState } from "react";
import {
  Wind,
  MapPin,
  Clock,
  Activity,
  ShieldCheck,
  ShieldAlert,
  RefreshCw,
  Info,
  AlertTriangle,
  Thermometer,
  CalendarDays,
  CheckCircle2,
  BarChart3,
  Radio,
  Check,
} from "lucide-react";

const API_URL =
  "https://fclp0middf.execute-api.ap-southeast-2.amazonaws.com";

const GROUNDS = [
  {
    id: "surat_01",
    name: "VNSGU Cricket Ground",
  },
  {
    id: "surat_02",
    name: "Lalbhai Contractor Stadium",
  },
  {
    id: "surat_03",
    name: "Katargam Cricket Ground",
  },
];

const TIME_ZONE = "Asia/Kolkata";
const FRESH_MINUTES = 60;
const STALE_MINUTES = 180;

const timeFormatter = new Intl.DateTimeFormat("en-IN", {
  hour: "numeric",
  minute: "2-digit",
  hour12: true,
  timeZone: TIME_ZONE,
});

const dateFormatter = new Intl.DateTimeFormat("en-IN", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: TIME_ZONE,
});

function validNumber(value) {
  return (
    value !== null &&
    value !== undefined &&
    value !== "" &&
    Number.isFinite(Number(value))
  );
}

function formatNumber(value, digits = 0) {
  return validNumber(value)
    ? Number(value).toFixed(digits)
    : "—";
}

function validDate(value) {
  return Boolean(value) &&
    Number.isFinite(new Date(value).getTime());
}

function formatTime(value) {
  return validDate(value)
    ? timeFormatter.format(new Date(value)).toUpperCase()
    : "—";
}

function formatDate(value) {
  if (!validDate(value)) return "Date unavailable";

  const target = dateFormatter.format(new Date(value));
  const today = dateFormatter.format(new Date());
  const tomorrow = dateFormatter.format(
    new Date(Date.now() + 86400000)
  );

  if (target === today) return "Today";
  if (target === tomorrow) return "Tomorrow";

  return target;
}

function formatRange(start, end) {
  const first = formatTime(start);
  const last = formatTime(end);

  if (first.slice(-2) === last.slice(-2)) {
    return `${first.slice(0, -2).trim()} – ${last}`;
  }

  return `${first} – ${last}`;
}

function formatAge(value) {
  if (!validNumber(value)) return "Unavailable";

  const minutes = Math.max(0, Math.round(Number(value)));
  const hours = Math.floor(minutes / 60);
  const remaining = minutes % 60;

  if (minutes === 0) return "Just now";
  if (hours === 0) return `${minutes} min ago`;

  return `${hours} h ${remaining} min ago`;
}

function getAirCategory(value) {
  if (!validNumber(value) || Number(value) < 0) {
    return { label: "Unavailable", className: "unknown" };
  }

  const pm = Number(value);

  if (pm <= 30)
    return { label: "Good", className: "good" };

  if (pm <= 60)
    return {
      label: "Satisfactory",
      className: "satisfactory",
    };

  if (pm <= 90)
    return { label: "Moderate", className: "moderate" };

  if (pm <= 120)
    return { label: "Poor", className: "poor" };

  if (pm <= 250)
    return { label: "Very Poor", className: "very-poor" };

  return { label: "Severe", className: "severe" };
}

function getConfidence(level, hasData, stale) {
  if (!hasData || stale) {
    return { label: "Low", className: "low" };
  }

  if (level === "high") {
    return { label: "High", className: "high" };
  }

  if (level === "moderate" || level === "medium") {
    return { label: "Medium", className: "medium" };
  }

  return { label: "Low", className: "low" };
}

function getFreshness(age) {
  if (!validNumber(age)) {
    return { label: "Unavailable", className: "unknown" };
  }

  if (age > STALE_MINUTES) {
    return { label: "Stale", className: "stale" };
  }

  if (age > FRESH_MINUTES) {
    return { label: "Aging", className: "aging" };
  }

  return { label: "Fresh", className: "fresh" };
}

function LoadingSkeleton() {
  return (
    <div
      className="loading-layout"
      role="status"
      aria-live="polite"
    >
      <p className="muted">Updating your practice window…</p>

      <section className="card skeleton-hero" aria-hidden="true">
        <div className="skeleton skeleton-short" />
        <div className="skeleton skeleton-large" />
        <div className="skeleton skeleton-medium" />
        <div className="skeleton skeleton-large" />
      </section>

      <div className="details-grid" aria-hidden="true">
        <section className="card skeleton-card">
          <div className="skeleton skeleton-medium" />
          <div className="skeleton skeleton-chart" />
        </section>

        <section className="card skeleton-card">
          <div className="skeleton skeleton-medium" />
          <div className="skeleton skeleton-large" />
          <div className="skeleton skeleton-short" />
        </section>
      </div>
    </div>
  );
}

function ErrorState({ onRetry }) {
  return (
    <section className="card error-state" aria-live="polite">
      <AlertTriangle className="error-icon" aria-hidden="true" />

      <h2>We couldn't load your recommendation</h2>

      <p className="muted">
        The data service may be temporarily unavailable.
        Check your internet connection and try again.
      </p>

      <button className="primary-button" onClick={onRetry}>
        <RefreshCw aria-hidden="true" />
        Try again
      </button>
    </section>
  );
}

function App() {
  const [ground, setGround] = useState("surat_01");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    async function fetchRecommendation() {
      setLoading(true);
      setError("");
      setData(null);

      try {
        const response = await fetch(
          `${API_URL}/recommend?ground_id=${ground}`,
          { signal: controller.signal }
        );

        const result = await response.json();

        if (!response.ok || !result.ok) {
          throw new Error(
            result.error || "Unable to load recommendation"
          );
        }

        if (!controller.signal.aborted) {
          setData(result);
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err.message);
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    fetchRecommendation();

    return () => controller.abort();
  }, [ground, refresh]);

  const practiceWindow = data?.recommended_window;
  const station = data?.ground?.station;

  const hasData =
    validNumber(data?.latest_pm25) &&
    Number(data.latest_pm25) >= 0;

  const age = validDate(data?.measured_at)
    ? Math.max(
        0,
        (Date.now() - new Date(data.measured_at).getTime()) /
          60000
      )
    : data?.confidence?.data_age_minutes;

  const freshness = getFreshness(age);
  const stale = freshness.className === "stale";

  const category = getAirCategory(data?.latest_pm25);

  const confidence = getConfidence(
    data?.confidence?.level,
    hasData,
    stale
  );

  const hasWindow =
    hasData &&
    !stale &&
    validDate(practiceWindow?.start) &&
    validDate(practiceWindow?.end) &&
    new Date(practiceWindow.start).getTime() > Date.now();

  const selectedGround = GROUNDS.find(
    (item) => item.id === ground
  );

  const reasons = Array.isArray(data?.confidence?.reasons)
    ? data.confidence.reasons
    : [];

  const sampleCount = data?.confidence?.sample_count;

  const ConfidenceIcon =
    confidence.className === "high"
      ? ShieldCheck
      : ShieldAlert;

  const retry = () => setRefresh((n) => n + 1);

  return (
    <div className="app">
      <header className="page-header">
        <div className="header-inner page-width">
          <div className="brand">
            <div className="brand-icon">
              <Wind aria-hidden="true" />
            </div>

            <div className="brand-copy">
              <h1>Clear Air Window</h1>
              <p>
                Pick the best time to practice when the air is bad.
              </p>
            </div>
          </div>

          <div className="header-status">
            <span
              className={`live-pill ${
                !loading && !error && hasData && !stale
                  ? "connected"
                  : ""
              }`}
            >
              <span className="status-dot" aria-hidden="true" />

              {loading
                ? "Updating"
                : error
                  ? "Unavailable"
                  : stale
                    ? "Stale data"
                    : hasData
                      ? "Live data"
                      : "No data"}
            </span>
          </div>
        </div>
      </header>

      <main className="dashboard page-width">
        <section
          className="ground-section"
          aria-labelledby="ground-heading"
        >
          <div className="section-heading">
            <div>
              <p className="label">Surat, Gujarat</p>
              <h2 id="ground-heading">Choose your ground</h2>
            </div>

            <button
              className="secondary-button"
              onClick={retry}
              disabled={loading}
              aria-label="Refresh recommendation"
            >
              <RefreshCw aria-hidden="true" />
              Refresh
            </button>
          </div>

          <div className="ground-grid">
            {GROUNDS.map((item) => {
              const selected = item.id === ground;

              const distance =
                data?.ground?.ground_id === item.id
                  ? station?.distance_km
                  : null;

              return (
                <button
                  key={item.id}
                  className={`ground-option ${
                    selected ? "selected" : ""
                  }`}
                  aria-pressed={selected}
                  onClick={() => setGround(item.id)}
                >
                  <MapPin
                    className="ground-icon"
                    aria-hidden="true"
                  />

                  <span className="ground-copy">
                    <strong>{item.name}</strong>

                    <span>
                      {validNumber(distance)
                        ? `${formatNumber(distance, 1)} km from station`
                        : "Surat"}
                    </span>
                  </span>

                  {selected && (
                    <Check
                      className="selection-icon"
                      aria-hidden="true"
                    />
                  )}
                </button>
              );
            })}
          </div>
        </section>

        {loading && <LoadingSkeleton />}

        {!loading && error && (
          <ErrorState onRetry={retry} />
        )}

        {!loading && !error && data && (
          <div className="results" aria-live="polite">
            <section
              className="card hero-card"
              aria-labelledby="best-window-heading"
            >
              {stale && (
                <div className="warning-banner">
                  <AlertTriangle aria-hidden="true" />
                  <p>
                    Pollution data is over 3 hours old.
                    Refresh before planning your practice.
                  </p>
                </div>
              )}

              <div className="hero-grid">
                <div className="window-panel">
                  <div className="label icon-label">
                    <CalendarDays aria-hidden="true" />
                    Best window
                  </div>

                  {hasWindow ? (
                    <>
                      <p className="window-date">
                        {formatDate(practiceWindow.start)}
                      </p>

                      <h2
                        className="window-time"
                        id="best-window-heading"
                      >
                        {formatRange(
                          practiceWindow.start,
                          practiceWindow.end
                        )}
                      </h2>

                      <p className="muted">
                        2-hour practice window · IST
                      </p>

                      <div className="weather-summary">
                        <span>
                          <Wind aria-hidden="true" />
                          {formatNumber(
                            practiceWindow.average_wind_kmh,
                            1
                          )}{" "}
                          km/h wind
                        </span>

                        <span>
                          <Thermometer aria-hidden="true" />
                          {formatNumber(
                            practiceWindow.average_temperature,
                            1
                          )}
                          °C
                        </span>
                      </div>
                    </>
                  ) : (
                    <>
                      <h2
                        className="window-time"
                        id="best-window-heading"
                      >
                        No window available
                      </h2>

                      <p className="muted">
                        {!hasData
                          ? "No recent reading near this ground."
                          : stale
                            ? "A newer pollution reading is needed."
                            : "No upcoming practice window is available."}
                      </p>
                    </>
                  )}
                </div>

                <div className="pollution-panel">
                  <p className="label icon-label">
                    <Activity aria-hidden="true" />
                    Latest PM2.5
                  </p>

                  <div className="pollution-value">
                    <strong>
                      {hasData
                        ? formatNumber(data.latest_pm25)
                        : "—"}
                    </strong>

                    <span>µg/m³</span>
                  </div>

                  <span
                    className={`category-badge ${category.className}`}
                  >
                    <Activity aria-hidden="true" />
                    {category.label}
                  </span>

                  <p className="muted">
                    Nearby station reading, not a forecast.
                  </p>
                </div>
              </div>

              <div className="confidence-panel">
                <div>
                  <p className="label">Confidence</p>

                  <p className="muted">
                    How much to trust this estimate.
                  </p>
                </div>

                <span
                  className={`confidence-badge ${confidence.className}`}
                >
                  <ConfidenceIcon aria-hidden="true" />
                  {confidence.label}
                </span>
              </div>

              <div className="hero-note">
                <Info aria-hidden="true" />
                <p>
                  A weather-based estimate, not a guarantee
                  of safe outdoor practice.
                </p>
              </div>
            </section>

            <div className="details-grid">
              <section
                className="card timeline-card"
                aria-labelledby="timeline-heading"
              >
                <div className="card-heading">
                  <BarChart3 aria-hidden="true" />
                  <h2 id="timeline-heading">
                    PM2.5 timeline
                  </h2>
                </div>

                <p className="muted">48-hour overview</p>

                <div className="timeline-empty">
                  <BarChart3 aria-hidden="true" />

                  <h3>Hourly data unavailable</h3>

                  <p className="muted">
                    The current data service provides the latest
                    pollution reading, not an hourly forecast.
                  </p>
                </div>

                <div className="timeline-footer">
                  <span className="label">Latest reading</span>

                  <strong>
                    {hasData
                      ? `${formatNumber(data.latest_pm25)} µg/m³`
                      : "Unavailable"}
                  </strong>
                </div>
              </section>

              <section
                className="card health-card"
                aria-labelledby="health-heading"
              >
                <div className="card-heading">
                  <Radio aria-hidden="true" />
                  <h2 id="health-heading">Data health</h2>
                </div>

                <div className="health-status">
                  <span
                    className={`health-badge ${freshness.className}`}
                  >
                    {freshness.className === "fresh" ? (
                      <CheckCircle2 aria-hidden="true" />
                    ) : (
                      <Clock aria-hidden="true" />
                    )}

                    {freshness.label}
                  </span>
                </div>

                <dl className="health-details">
                  <div>
                    <dt>Nearest station</dt>
                    <dd>
                      {station?.name || "Unavailable"}
                    </dd>
                  </div>

                  <div>
                    <dt>Distance from ground</dt>
                    <dd>
                      {validNumber(station?.distance_km)
                        ? `${formatNumber(station.distance_km, 1)} km`
                        : "—"}
                    </dd>
                  </div>

                  <div>
                    <dt>Last reported</dt>
                    <dd>{formatAge(age)}</dd>
                  </div>

                  <div>
                    <dt>Pollution measurements</dt>
                    <dd>
                      {validNumber(sampleCount)
                        ? formatNumber(sampleCount)
                        : "—"}
                    </dd>
                  </div>
                </dl>

                {stale && (
                  <p className="health-warning">
                    <AlertTriangle aria-hidden="true" />
                    This reading is too old for a recommendation.
                  </p>
                )}
              </section>
            </div>

            <section
              className="card explanation-card"
              aria-labelledby="explanation-heading"
            >
              <div className="card-heading">
                <Info aria-hidden="true" />

                <h2 id="explanation-heading">
                  Why this window?
                </h2>
              </div>

              <p className="muted">
                {selectedGround?.name || "Selected ground"}
              </p>

              {hasWindow ? (
                <ul className="reason-list">
                  <li>
                    <CheckCircle2 aria-hidden="true" />

                    <div>
                      <strong>Relative suitability</strong>

                      <p>
                        This window has the lowest relative score
                        among the evaluated practice hours.
                      </p>
                    </div>
                  </li>

                  <li>
                    <Wind aria-hidden="true" />

                    <div>
                      <strong>Weather conditions</strong>

                      <p>
                        Forecast wind averages{" "}
                        {formatNumber(
                          practiceWindow.average_wind_kmh,
                          1
                        )}{" "}
                        km/h, with an average temperature of{" "}
                        {formatNumber(
                          practiceWindow.average_temperature,
                          1
                        )}
                        °C.
                      </p>
                    </div>
                  </li>

                  <li>
                    <Info aria-hidden="true" />

                    <div>
                      <strong>Confidence and limitations</strong>

                      <p>
                        {reasons.length
                          ? reasons.join(". ") + "."
                          : "Confidence depends on the quality and freshness of available measurements."}
                      </p>
                    </div>
                  </li>
                </ul>
              ) : (
                <div className="explanation-empty">
                  <Info aria-hidden="true" />

                  <p>
                    {stale
                      ? "Wait for a newer pollution measurement before choosing a practice window."
                      : data.explanation ||
                        "More data is needed to recommend a practice window."}
                  </p>
                </div>
              )}
            </section>

            <div className="disclaimer">
              <AlertTriangle aria-hidden="true" />

              <p>
                Recommendations are relative estimates, not
                future PM2.5 predictions. Check official air
                quality advisories before outdoor exercise.
              </p>
            </div>
          </div>
        )}
      </main>

      <footer className="page-footer page-width">
        <p>Data: OpenAQ and Open-Meteo. Built on AWS.</p>
      </footer>
    </div>
  );
}

export default App;