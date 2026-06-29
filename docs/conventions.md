# Engineering Conventions

This document defines implementation conventions used throughout Annuminas. These conventions exist to keep the repository consistent as additional services are added.

## Repository Structure

### Terraform

Each infrastructure platform owns its own root.

Example:

terraform/
└── kubernetes/
    └── palantir/

Terraform modules should be self-contained and reusable.

---

### Services

Custom applications belong under:

services/

Each service should follow:

service/
├── src/
├── Dockerfile
├── requirements.txt
└── .dockerignore

---

### Secrets

Each service owns its own encrypted SOPS file.

Example:

secrets/
├── grafana.yaml
├── proxmox-exporter.yaml
└── ambient-weather-exporter.yaml

Avoid combining unrelated secrets into a single file.

---

## Container Images

Images are published to GitHub Container Registry.

Naming:

ghcr.io/tchameroy/<service>

Deploy explicit version tags.

Preferred:

v0.1.0

Avoid:

latest

---

## Kubernetes

All stateless custom services should be deployed as Kubernetes Deployments.

Each service should include:

- Deployment
- Service
- ServiceMonitor

Additional resources such as ConfigMaps, Ingresses, or PersistentVolumes should only be added when required.

---

## Python Services

Python services should:

- expose Prometheus metrics
- expose health metrics
- use Python logging
- run a single foreground process
- be configured through environment variables

---

## Logging

Applications should log to stdout/stderr.

Do not write application log files.

Use INFO for lifecycle events.

Use DEBUG for repetitive operational details.

Use ERROR for failures.

---

## Metrics

Avoid unnecessary labels.

Avoid labels that contain:

- timestamps
- IDs
- coordinates
- addresses
- MAC addresses

Only expose metrics that are expected to be operationally useful.

---

## Terraform

Terraform is the source of truth.

Avoid manual kubectl changes except during troubleshooting.

Modules should expose configurable values through variables.

Provide sensible defaults where appropriate.

---

## Documentation

Each service should contain its own README under the docs/ folder explaining:

- Purpose
- Environment variables
- Metrics exposed
- Local development
- Deployment

Repository-wide documentation belongs under docs/.