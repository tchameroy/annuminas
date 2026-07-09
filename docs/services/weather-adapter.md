# Weather Adapter

## Overview

The weather adapter is a lightweight FastAPI service that retrieves weather forecast data from the National Weather Service (NWS) API and exposes a simplified interface for consumption by Grafana and Henneth.

The original goal was to display a multi-day forecast on the Henneth dashboard without introducing another exporter, Prometheus metrics source, or complex weather service dependency.

The service currently provides:

- Daily forecast API endpoint
- Raw NWS forecast passthrough endpoint
- Dashboard-oriented HTML forecast view
- In-memory caching
- Prometheus metrics
- Health endpoint

The adapter runs as a Kubernetes deployment on Palantir.

---

## Design Goals

### Requirements

- Free weather data source
- No paid API dependencies
- Easy Grafana integration
- Minimal infrastructure footprint
- No long-term weather storage requirements
- Preserve user location privacy in the public repository

### Non-Goals

- Historical weather storage
- Forecast alerting
- Severe weather notifications
- Weather radar imagery
- Prometheus as the primary weather datastore

---

# Architecture

```text
National Weather Service API
            │
            │ HTTPS
            ▼
    weather-adapter
       (FastAPI)
            │
    ┌───────┼────────┐
    │       │        │
    ▼       ▼        ▼

/forecast/daily
/forecast/raw
/forecast/view

            │
            ▼

        Grafana
            │
            ▼

         Henneth
```

---

# Why an Adapter Was Built

The original implementation explored consuming the NWS API directly from Grafana using the Infinity datasource.

That approach worked, but several limitations appeared:

- NWS forecasts are structured as day/night periods rather than daily highs and lows.
- Grafana transforms were required to combine daytime and nighttime entries.
- Transform-heavy panels are difficult to align with Grafana alerting.
- Dashboard logic became tightly coupled to the NWS response format.
- Layout experimentation inside Grafana became cumbersome.

While the same data could technically be consumed directly by Grafana, the adapter provided:

- Stable API contract.
- Simplified dashboard queries.
- Easier UI experimentation.
- Future flexibility.

---

# Data Source

The adapter consumes the National Weather Service forecast endpoint:

```text
https://api.weather.gov/gridpoints/<office>/<x>,<y>/forecast
```

Examples:

```text
https://api.weather.gov/gridpoints/LOX/155,45/forecast
```

The forecast URL is supplied through Kubernetes secrets:

```text
NWS_FORECAST_URL
```

This prevents location information from being committed into the public repository.

---

# Forecast Processing

The NWS API provides alternating forecast periods:

```text
Today
Tonight
Friday
Friday Night
Saturday
Saturday Night
```

The adapter pairs daytime and nighttime periods together to produce:

```json
{
  "day": "Friday",
  "high": 89,
  "low": 59
}
```

Each forecast entry contains:

- Day name
- Date
- High temperature
- Low temperature
- Forecast text
- Detailed forecast
- Wind
- Rain probability
- Icon URL
- Emoji representation

---

# Emoji Mapping

Early versions used the icon images provided by the NWS API.

This approach was eventually abandoned because:

- NWS icons were visually inconsistent.
- Icons consumed excessive screen space.
- The dashboard favored a simplified glanceable design.
- Emoji render cleanly on Linux and Grafana.

Forecast text is now mapped to weather emojis:

| Forecast Type | Emoji |
|---|---|
| Thunderstorms | ⛈️ |
| Rain | 🌧️ |
| Snow | ❄️ |
| Cloudy | ☁️ |
| Partly Cloudy | ⛅ |
| Sunny | ☀️ |
| Unknown | ❔ |

---

# Cache Design

The adapter uses an in-memory cache.

Cached objects:

- Raw NWS response
- Processed daily forecast
- Fetch timestamp

Configuration:

```text
CACHE_TTL_MINUTES=15
```

Flow:

```text
Request
    │
    ▼

Cache valid?
    │
 ┌──┴──┐
 │     │
Yes    No
 │     │
 │     ▼
 │  Query NWS
 │     │
 │  Rebuild forecast
 │     │
 └─────┘
    │
    ▼

Return response
```

---

# API Endpoints

## Health

```text
GET /healthz
```

Response:

```json
{
  "status": "ok"
}
```

---

## Daily Forecast

```text
GET /forecast/daily
```

Returns:

```json
{
  "fetchedAt": "...",
  "expiresAt": "...",
  "cacheTtlMinutes": 15,
  "forecast": []
}
```

---

## Raw Forecast

```text
GET /forecast/raw
```

Returns the original NWS payload.

Useful for:

- Debugging
- Future development
- Dashboard experimentation

---

## Dashboard View

```text
GET /forecast/view
```

Returns a pre-rendered HTML dashboard component designed specifically for Henneth.

Features:

- Single-row layout
- Emoji weather icons
- High / low temperatures
- Responsive spacing
- Transparent background support
- Mountain Time footer

---

# Dashboard Evolution

Several layouts were explored:

## Version 1

- Grafana table panel
- Infinity datasource
- NWS icons
- Day/night periods

Problems:

- Difficult to read
- Required transforms
- Poor use of vertical space

---

## Version 2

- Card layout
- NWS icons
- Rain percentage
- Wind speed

Problems:

- Too visually busy
- Excessive information density

---

## Version 3 (Current)

- Emoji icons
- Single-row layout
- High / low temperatures only
- Updated timestamp
- Transparent background

The dashboard intentionally optimizes for glanceability:

- Is it hot?
- Is rain likely?
- Are storms approaching?

Detailed weather information remains available in WeatherWise and radar panels.

---

# Metrics

The adapter exposes Prometheus metrics.

Examples:

- Request count
- Request duration
- Forecast refresh count
- Forecast refresh failures
- Last successful refresh timestamp

Potential alert:

```promql
time() - weather_adapter_last_successful_refresh_timestamp_seconds > 3600
```

Alert meaning:

```text
Weather data has not refreshed for over one hour.
```

---

# Kubernetes Deployment

The adapter is deployed through Terraform.

Features:

- Kubernetes Deployment
- Kubernetes Service
- NodePort exposure
- Prometheus scraping
- Secret-driven configuration
- SOPS-managed secrets

Image updates during development use:

```hcl
image_pull_policy = "Always"
```

Typical workflow:

```bash
docker buildx build \
  --platform linux/amd64 \
  --push

terraform apply

kubectl rollout restart deployment/weather-adapter
```

---

# Future Ideas

Potential future enhancements:

- Severe weather panel
- Watches and warnings endpoint
- Radar integration
- Forecast confidence indicators
- Nighttime forecast mode
- Hourly forecast endpoint
- Animated weather transitions
- Seasonal themes

Current priority remains maintaining a clean, glanceable dashboard for Henneth.