# Ambient Weather Exporter

## Overview

The Ambient Weather Exporter is a custom Python service that integrates the Ambient Weather REST API into the Annuminas observability platform.

The service periodically polls the Ambient Weather API, transforms the returned weather data into Prometheus metrics, and exposes those metrics via an HTTP endpoint for Prometheus to scrape.

The exporter was developed because no existing Prometheus exporter met the requirements of the project, specifically around deployment flexibility, metric selection, and future extensibility.

---

# Goals

The exporter is intended to:

* Integrate Ambient Weather with Prometheus.
* Expose only operationally useful metrics.
* Remain lightweight and stateless.
* Run as a Kubernetes Deployment.
* Follow the same deployment model as future custom Annuminas services.

---

# Architecture

```
Ambient Weather API
        │
        ▼
aioambient
        │
        ▼
ambient-weather-exporter
        │
        ▼
/metrics
        │
        ▼
Prometheus
        │
        ▼
Grafana
```

The exporter performs a scheduled API poll every 60 seconds.

Each successful poll updates an in-memory Prometheus metric registry.

Prometheus scrapes the exporter independently of the Ambient Weather polling interval.

---

# Technologies

| Component                 | Purpose                      |
| ------------------------- | ---------------------------- |
| Python 3.13               | Service runtime              |
| aioambient                | Ambient Weather API client   |
| prometheus-client         | Metric exposition            |
| Docker                    | Container packaging          |
| GitHub Container Registry | Container image distribution |
| Terraform                 | Kubernetes deployment        |
| Kubernetes                | Service runtime              |
| Prometheus                | Metric collection            |
| Grafana                   | Visualization                |

---

# Polling Strategy

The exporter polls the Ambient Weather API every 60 seconds.

This interval was selected because:

* Ambient Weather limits API usage to one request per second per API key.
* One-minute resolution provides useful historical trends.
* Additional granularity provides minimal operational value while increasing storage requirements.

---

# Metrics

The exporter exposes the following categories of metrics.

## Environmental Metrics

### Temperature

Collected for every available sensor.

Metric:

```
ambient_weather_temperature_f
```

---

### Humidity

Collected for every available sensor.

Metric:

```
ambient_weather_humidity_percent
```

---

### Feels Like Temperature

Collected where provided by Ambient Weather.

Metric:

```
ambient_weather_feels_like_f
```

---

### Dew Point

Collected where available.

Metric:

```
ambient_weather_dew_point_f
```

---

### Rainfall

The exporter exposes cumulative rainfall totals.

Metric:

```
ambient_weather_rainfall_inches
```

Periods:

* hourly
* event
* daily
* weekly
* monthly
* yearly

---

### Wind

Metrics:

```
ambient_weather_wind_speed_mph
ambient_weather_wind_gust_mph
ambient_weather_wind_direction_degrees
```

---

# Exporter Health Metrics

The exporter exposes internal health metrics.

```
ambient_weather_up
```

Indicates whether the most recent API poll succeeded.

```
ambient_weather_scrape_duration_seconds
```

Duration of the most recent API request.

```
ambient_weather_scrape_errors_total
```

Total number of failed API polls.

```
ambient_weather_last_successful_scrape_timestamp_seconds
```

Unix timestamp of the most recent successful poll.

---

# Metrics Intentionally Omitted

Several values exposed by Ambient Weather are intentionally excluded.

These include:

* Barometric pressure
* Solar radiation
* UV index
* GPS coordinates
* Station address
* Elevation
* MAC address
* Timezone
* Device metadata

These values either provide limited operational value or unnecessarily increase metric cardinality.

---

# Labels

Sensor-based metrics use a single label:

```
sensor
```

Sensor identifiers correspond to Ambient Weather sensor numbers.

Friendly names will be applied within Grafana dashboards rather than inside the exporter to avoid maintaining duplicate configuration.

---

# Configuration

The exporter is configured entirely through environment variables.

| Variable                | Description                     |
| ----------------------- | ------------------------------- |
| AMBIENT_APPLICATION_KEY | Ambient Weather application key |
| AMBIENT_API_KEY         | Ambient Weather API key         |
| POLL_INTERVAL_SECONDS   | API polling interval            |
| METRICS_PORT            | HTTP metrics endpoint           |

Secrets are injected into Kubernetes through Terraform-managed Kubernetes Secrets generated from SOPS-encrypted files.

---

# Containerization

The exporter is packaged as a Docker image.

Images are published to GitHub Container Registry.

Example:

```
ghcr.io/tchameroy/ambient-weather-exporter:v0.1.0
```

Version tags should be immutable.

---

# Kubernetes Deployment

The exporter is deployed to the Palantir Kubernetes cluster using Terraform.

Resources created include:

* Deployment
* Service
* Secret
* ServiceMonitor

Prometheus automatically discovers the exporter using the ServiceMonitor.

---

# Logging

The exporter logs to stdout using Python's logging module.

Startup information includes:

* Service startup
* Metrics endpoint
* Poll interval

Operational errors include full exception stack traces.

---

# Future Enhancements

Potential future improvements include:

* Configurable sensor aliases.
* Additional environmental sensors as they are added to the weather station.
