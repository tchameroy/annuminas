# UniFi Protect Snapshot Service

## Overview

The UniFi Protect Snapshot Service is a custom Python service developed as part of Annuminas. Its purpose is to periodically retrieve the latest snapshot from configured UniFi Protect cameras and expose them over HTTP for Grafana and future services.

Rather than streaming live video, the service maintains only the most recent image from each configured camera. This provides lightweight, frequently updated camera views while minimizing load on the UniFi Protect server.

The service is designed as a reusable platform component, not simply a Grafana integration.

---

## Goals

- Authenticate to UniFi Protect using a dedicated local Protect account.
- Retrieve snapshots from one or more configured cameras.
- Store only the latest snapshot for each camera.
- Expose snapshots over HTTP.
- Export Prometheus metrics.
- Deploy as a Kubernetes workload managed by Terraform.
- Make camera configuration simple to expand as additional cameras are installed.

---

## Architecture

```text
                UniFi Protect
                      │
                 HTTPS Login
                      │
                      ▼
      UniFi Protect Snapshot Service
      ├── Authentication
      ├── Snapshot Retrieval
      ├── HTTP API
      ├── Prometheus Metrics
      └── Persistent Storage
               │
      ┌────────┴────────┐
      ▼                 ▼
   Grafana        Future Services
```

---

## Repository Layout

```text
services/
└── unifi-protect-snapshot/
    ├── config/
    │   └── cameras.yaml
    ├── src/
    │   └── unifi_protect_snapshot/
    │       ├── __init__.py
    │       └── main.py
    ├── Dockerfile
    └── requirements.txt

terraform/
└── kubernetes/
    └── palantir/
        └── modules/
            └── unifi-protect-snapshot/
```

---

## Camera Configuration

Camera configuration lives alongside the application source.

```text
services/unifi-protect-snapshot/config/cameras.yaml
```

Example:

```yaml
cameras:
  - name: doorbell
    display_name: Doorbell
    id: 6343094a0099b603870060d6
    enabled: true
    refresh_seconds: 10

  - name: g3-instant
    display_name: G3 Instant
    id: 643f00d303848a03870061ff
    enabled: true
    refresh_seconds: 10

  - name: coop
    display_name: Chicken Coop
    id: 6a3da90600032e03e45936f4
    enabled: true
    refresh_seconds: 10

  - name: run
    display_name: Chicken Run
    id: 6a3ed15500402e03e45a6d2e
    enabled: true
    refresh_seconds: 10
```

Terraform reads this file directly when creating the Kubernetes ConfigMap, making `cameras.yaml` the single source of truth.

---

## Storage

The service mounts a Kubernetes PersistentVolumeClaim at:

```text
/data
```

Directory layout:

```text
/data
├── coop
│   ├── latest.jpg
│   └── metadata.json
├── run
│   ├── latest.jpg
│   └── metadata.json
├── doorbell
│   ├── latest.jpg
│   └── metadata.json
└── g3-instant
    ├── latest.jpg
    └── metadata.json
```

Only the latest snapshot is stored.

Each refresh overwrites the previous image and metadata.

Historical storage is intentionally not implemented since UniFi Protect already maintains recording history.

---

## HTTP API

### Health Check

```text
GET /healthz
```

### Camera List

```text
GET /cameras
```

### Latest Snapshot

```text
GET /cameras/{camera}/latest.jpg
```

Examples:

```text
/cameras/coop/latest.jpg
/cameras/run/latest.jpg
/cameras/doorbell/latest.jpg
/cameras/g3-instant/latest.jpg
```

### Camera Metadata

```text
GET /cameras/{camera}/metadata.json
```

### Prometheus Metrics

```text
GET /metrics
```

---

## Kubernetes Resources

Terraform deploys the following resources:

- Deployment
- Service
- ConfigMap
- Secret
- PersistentVolumeClaim
- ServiceMonitor

Configuration ownership is intentionally separated:

| Component | Managed By |
|-----------|------------|
| Python application | Service |
| Camera configuration | Service |
| Credentials | SOPS |
| Kubernetes resources | Terraform |

---

## Authentication

Authentication is performed using a dedicated local UniFi Protect account.

Credentials are stored as an encrypted SOPS secret and injected into the container through a Kubernetes Secret.

---

## Grafana Integration

Grafana loads images directly from the snapshot service over HTTP.

Example:

```text
http://palantir.ennor:30100/cameras/coop/latest.jpg
```

The dashboard appends a timestamp query parameter to prevent browser caching and ensure the latest image is always displayed.

---

## Current Cameras

| Camera | Purpose |
|---------|---------|
| Doorbell | Front door monitoring |
| Chicken Coop | Coop interior |
| Chicken Run | Chicken run |
| G3 Instant | General purpose indoor camera |

Adding another camera only requires updating `cameras.yaml`.

---

## Current Design Decisions

### Single Source of Truth

Camera configuration exists only once within the repository.

Terraform consumes the service's configuration rather than maintaining a duplicate copy.

### Persistent Storage

A PersistentVolumeClaim is used even though only the latest image is retained.

This ensures snapshots survive pod recreation while keeping the service stateless.

### Latest Snapshot Only

The service intentionally stores only a single snapshot per camera.

Advantages:

- Constant disk usage
- No pruning logic
- No archival management
- Historical recordings remain available within UniFi Protect

### Simple Python Structure

The service currently consists of a single `main.py`.

This mirrors the existing Ambient Weather and Omlet exporters, maintaining consistency across Annuminas.

Once the platform reaches a stable v1 state, the service will be refactored into multiple modules as part of a Python learning exercise.

---

## Future Enhancements

### v2

- Per-camera refresh intervals
- Retry and backoff logic
- Snapshot-on-demand endpoint
- Automatic camera discovery
- Improved error handling
- Camera health metrics

### v3

- Doorbell event integration
- Motion-triggered snapshots
- Optional historical archive
- Image resizing
- Wildlife, person, and package detection metadata

---

## Lessons Learned

Several architectural decisions were made during development:

- Camera configuration belongs with the service rather than Terraform.
- Terraform should consume application configuration instead of duplicating it.
- Runtime snapshot data should live on persistent storage and never be committed to Git.
- Keeping only the latest snapshot eliminates unnecessary storage management while leveraging UniFi Protect for historical recordings.
- The snapshot service is designed as a reusable platform component that can support Grafana, Henneth, and future applications without modification.

---

## Henneth Integration

The UniFi Protect Snapshot Service is one of the core services powering the Henneth household dashboard.

Current functionality includes:

- Chicken coop snapshot
- Chicken run snapshot
- Front door snapshot

Future enhancements will include:

- Doorbell popup overlay
- Motion event integration
- Camera-aware alerts
- Dashboard automation based on Protect events

The goal is to provide a glanceable, real-time view of the property while keeping the underlying architecture modular and reusable across the Annuminas platform.