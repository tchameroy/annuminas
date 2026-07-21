# Observability Architecture

## Overview

The observability stack is the core of Annuminas. It provides metric
collection, visualization, alerting, and long-term storage for both
Kubernetes workloads and physical infrastructure.

The design goal is to keep the stack simple to operate while still
following patterns commonly used in production environments.

Primary responsibilities:

-   Collect metrics from Kubernetes, infrastructure, and custom
    exporters.
-   Visualize data through Grafana dashboards.
-   Generate alerts.
-   Preserve metrics beyond local Prometheus retention.
-   Keep the entire stack reproducible through Terraform.

------------------------------------------------------------------------

## Architecture

```text
Exporters
    |
    v
Prometheus
    |
    v
Thanos Sidecar
    |
    v
SeaweedFS
    ^
    |
Thanos Compactor

Grafana Dashboards & Alerts
            |
            v
       Thanos Query
            |
    +-------+--------+
    |                |
    v                v
Prometheus      Store Gateway
 Sidecar              |
                       v
                  SeaweedFS
```

------------------------------------------------------------------------

## Components

### Prometheus

Prometheus is responsible for:

- Scraping metrics.
- Storing recent data locally.
- Serving as the metrics backend for dashboards and Grafana-managed alerts.

Current local retention:

``` text
15 days
```

Prometheus intentionally keeps a relatively small retention window
because historical metrics are shipped to object storage.

------------------------------------------------------------------------

### Grafana

Grafana is the primary visualization layer.

Responsibilities:

-   Dashboards.
-   Alert management.
-   Operational views for Henneth.
-   Querying historical and real-time metrics.

Current datasource:

``` text
http://thanos-query.palantir.svc.cluster.local:10902
```

------------------------------------------------------------------------

### Thanos

Thanos extends Prometheus with long-term storage and global querying.

Components:

-   Sidecar
-   Query
-   Store Gateway
-   Compactor

Responsibilities:

-   Upload Prometheus blocks to object storage.
-   Expose a single PromQL endpoint.
-   Read historical data.
-   Compact TSDB blocks.
-   Support future multi-cluster expansion.

------------------------------------------------------------------------

### SeaweedFS

SeaweedFS provides S3-compatible object storage.

Reasons for choosing SeaweedFS:

-   Self-hosted.
-   S3 compatible.
-   Lightweight.
-   Actively maintained.
-   MinIO's upstream server and operator projects were archived.

Current bucket:

``` text
annuminas-thanos
```

SeaweedFS acts as the long-term metrics database.

------------------------------------------------------------------------

## Exporters

The stack currently ingests metrics from:

### Infrastructure

-   Node Exporter
-   kube-state-metrics
-   Kubernetes control plane metrics
-   Proxmox exporter

### Homelab Services

-   Ambient Weather exporter
-   Omlet exporter
-   Weather adapter
-   Unifi Protect snapshot service

Future exporters under consideration:

-   UPS metrics
-   Honeywell
-   Kasa
-   UniFi metrics
-   Tailscale

------------------------------------------------------------------------

## Terraform Layout

``` text
terraform/kubernetes/palantir/
└── modules/
    ├── grafana/
    ├── kube-prometheus-stack/
    ├── seaweedfs/
    ├── thanos/
    ├── ambient-weather-exporter/
    ├── omlet-exporter/
    ├── weather-adapter/
    └── unifi-protect-snapshot/
```

------------------------------------------------------------------------

## Storage Strategy

### Local storage

Prometheus stores recent data on a local PVC:

``` text
50 GiB
```

Purpose:

-   Fast queries.
-   Alert evaluation.
-   Protection from temporary object storage outages.

### Long-term storage

SeaweedFS stores historical TSDB blocks.

Retention policy:

``` text
Unlimited (currently)
```

Retention is intentionally left unset until enough real-world storage
data has been collected to estimate long-term growth.

Planned evaluation:

1.  Measure SeaweedFS growth over approximately 30 days.
2.  Estimate daily storage usage.
3.  Select a retention period.

------------------------------------------------------------------------

## Alerting

Grafana manages alert definitions, evaluation, notification policies, and contact points. No alert rules have been configured yet.

When alerts are added, Grafana will evaluate their queries through the Thanos datasource.

------------------------------------------------------------------------

## Design Decisions

### Why Grafana is deployed separately

Grafana is managed independently from `kube-prometheus-stack` to allow:

-   Independent upgrades.
-   Custom provisioning.
-   Cleaner Terraform ownership.

### Why Grafana manages alerting

Grafana alert evaluation is mature and tightly integrated with the
existing stack.

### Why Thanos was added

Thanos provides:

-   Long-term retention.
-   A unified query endpoint.
-   Future scalability.
-   Object-storage-backed durability.

### Why object storage was chosen

Object storage separates long-term retention from Prometheus itself and
avoids continually increasing local PVC sizes.

------------------------------------------------------------------------

## Future Work

Potential future improvements:

-   Retention policies.
-   Downsampling.
-   Additional Prometheus instances.
-   Multi-cluster monitoring.
-   Storage growth dashboards.
-   Backup and disaster recovery procedures.

------------------------------------------------------------------------

## Notes

The observability stack is intentionally designed so that exporters,
storage, querying, visualization, and alerting remain loosely coupled.

Prometheus handles metric collection.

Grafana handles visualization and alerting.

Thanos handles historical storage and query fan-out.

Grafana provides visualization and alerting.

SeaweedFS provides durable storage.

Terraform manages everything.