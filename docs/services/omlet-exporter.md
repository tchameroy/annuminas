# Omlet Exporter

## Overview

The Omlet Exporter is a custom Prometheus exporter developed for the Annuminas observability platform. It interfaces with the Omlet Smart Auto Door API using the official Python SDK and exposes operational telemetry for Prometheus and Grafana.

The exporter was intentionally designed to expose metrics that are operationally useful rather than mirroring every available field returned by the API.

---

## Purpose

The primary goals of the exporter are:

- Monitor chicken door status
- Monitor battery health
- Monitor ambient light level reported by the door
- Monitor automatic open/close configuration
- Support alerting for abnormal door behavior
- Provide historical telemetry for troubleshooting door automation

---

## Architecture

```
Omlet Cloud API
        │
        ▼
Official Python SDK
        │
        ▼
Omlet Exporter
        │
        ▼
Prometheus
        │
        ▼
Grafana
```

The exporter runs as a Kubernetes Deployment within the **palantir** cluster and exposes Prometheus metrics over HTTP.

---

## Repository Layout

```
services/
└── omlet-exporter/
    ├── Dockerfile
    ├── requirements.txt
    └── src/
        └── omlet_exporter/
            ├── __init__.py
            └── main.py
```

---

## Deployment

Container Image

```
ghcr.io/tchameroy/annuminas/omlet-exporter
```

Deployment

- Kubernetes Deployment
- Kubernetes Service
- ServiceMonitor
- Terraform managed

Namespace

```
palantir
```

---

## Authentication

The exporter authenticates using an Omlet API key.

The API key is stored as a Kubernetes Secret encrypted with SOPS.

Environment Variables

| Variable | Description |
|-----------|-------------|
| OMLET_API_KEY | Omlet API Key |
| EXPORTER_PORT | Metrics port |
| POLL_INTERVAL_SECONDS | Poll interval |

---

## Metrics

### Device

- API availability
- Last scrape timestamp
- Device metadata
- Battery percentage
- Device uptime
- Wi-Fi signal strength

---

### Door

- Door state
- Door fault
- Door light level
- Last open timestamp
- Last close timestamp

---

### Configuration

General

- Timezone
- Language
- Overnight sleep configuration

Door

- Open mode
- Close mode
- Open time
- Close time
- Open light threshold
- Close light threshold
- Door delays

Light

- Light mode
- Auto light timing

---

### Actions

Available actions

Pending actions

---

## Metric Design Philosophy

This exporter intentionally does **not** expose every API field.

Metrics are selected using the following principles:

- Operationally useful
- Useful for alerting
- Useful for Grafana dashboards
- Low Prometheus cardinality
- Numeric values are exposed as metric values whenever possible
- Configuration values are exposed only when useful for troubleshooting

Examples:

Good metrics

- Battery %
- Door state
- Light level
- Door thresholds

Avoided metrics

- Firmware version
- Device IDs
- Door color
- User information
- Group information

---

## Dashboard Goals

Primary dashboard information:

- Door open/closed
- Current light level
- Configured light thresholds
- Battery percentage
- Last door activity

Additional engineering dashboards may expose:

- Configuration values
- Device uptime
- Wi-Fi signal
- Action state

---

## Current Investigation

One purpose of the exporter is to investigate inconsistent automatic door closing behavior while operating on battery power.

The exporter is collecting telemetry to determine:

- Actual light level at door close
- Delay between threshold crossing and door closure
- Differences between battery and external power operation

This investigation will determine whether the observed delay is caused by:

- Battery sleep behavior
- Firmware logic
- Light threshold hysteresis
- Cloud communication delays

---

## Future Enhancements

Potential improvements include:

- Derived "time below close threshold" metric
- Door state change duration metrics
- Historical battery trend analysis
- Additional alerting metrics
- Event counters
- Health metrics for API latency and failures

## Version History

### v0.1.0

- Initial exporter implementation

### v0.1.1

- Initial Kubernetes deployment

### v0.1.2

- Metric cleanup
- Reduced label cardinality

### v0.1.3

- Wi-Fi signal exported as numeric dBm metric
- Simplified door state metric (1=open, 0=closed)
- Removed unnecessary configuration metrics