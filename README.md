# Annuminas

Annuminas is a continually evolving home observability and infrastructure platform built around automation, reproducibility, and operational simplicity.

The project serves as both a working environment and a place to explore new technologies and patterns. While it currently focuses on monitoring and observability, the long-term goal is to grow into a broader platform for infrastructure, telemetry, automation, and home integrations.

The environment is intentionally built using infrastructure as code and open source tooling, with an emphasis on maintainability, documentation, and high signal observability.

## Current Architecture

The platform currently runs on Proxmox with workloads deployed to a Kubernetes cluster.

```text
Proxmox
└── Palantir
    ├── Prometheus
    ├── Grafana (Beacons)
    └── various exporters
```

## Technologies

### Infrastructure

- Proxmox VE
- Ubuntu Server
- Kubernetes (kubeadm)
- Flannel

### Automation

- Ansible
- Terraform
- Helm

### Observability

- Grafana
- Prometheus
- Alertmanager
- Node Exporter
- kube-state-metrics
- Proxmox Exporter

### Tooling

- SOPS
- age
- GPG
- GitHub
- kubectl
- jq
- yq

## Repository Layout

```text
.
├── ansible/      # Host provisioning and configuration
├── terraform/    # Infrastructure definitions
├── kubernetes/   # Kubernetes resources
├── secrets/      # Example secrets and documentation
└── docs/         # Additional documentation
```

## Design Principles

### Infrastructure as Code

Infrastructure should be reproducible and version controlled.

### Open Source First

Preference is given to open source tooling and self hosted solutions whenever practical.

### High Signal Observability

Monitoring should provide actionable insight while minimizing unnecessary noise and alert fatigue.

### Documentation

Operational knowledge should live alongside the infrastructure it describes.

### Simplicity

Additional complexity should provide clear operational value.

## Current Focus

- Kubernetes platform operations
- Monitoring and alerting
- Infrastructure automation
- Secret management with SOPS
- Grafana dashboards
- Prometheus metric collection
- Home telemetry integrations

## Future Goals

Planned areas of exploration include:

- VictoriaMetrics for long-term metric storage
- Multi-cluster management
- Environmental sensor integrations
- Weather station telemetry
- Camera and image integrations
- Event-driven automation
- Home status dashboards
- Smart device integrations
- Notification and alert workflows

## Naming

The project uses Tolkien-inspired names for major components.

| Component | Name | Reference |
|------------|------|------------|
| Repository | **Annuminas** | The ancient capital of Arnor, representing the foundation of the environment. |
| Proxmox Host | **Moria** | The great underground kingdom of the Dwarves. Serves as the physical virtualization host that provides the compute and storage foundation for the Annuminas platform. |
| Kubernetes Cluster | **Palantir** | The seeing-stones that provided visibility across great distances, representing the central platform and observability core. |
| Grafana Deployment | **Beacons** | Inspired by the Beacons of Gondor, responsible for communicating and visualizing information. |
| Household Display | **Henneth** | Sindarin for "window." The presentation layer of Annuminas, providing a window into the state of the homestead. The name also serves as a play on words to one of the project's original motivations of monitoring the chickens. |
| PostgreSQL database server | **Mazarbul** | The Chamber of Mazarbul was the Chamber of Records in Moria, making it a natural name for persistent shared data and records. |
| DNS Domain | **Ennor** | Sindarin for "Middle-earth." Used as the local DNS namespace provided by the UDM Pro, representing the environment in which the Annuminas infrastructure operates. |

## Security

Sensitive information is intentionally excluded from the repository.

Secrets are managed separately and encrypted. Example files and documentation are provided where appropriate.

```text
secrets/
├── README.md
└── *.example.yaml
```

## Roadmap

The platform is intended to evolve over time as new technologies, integrations, and operational patterns are explored. The repository will continue to expand beyond its current observability focus while maintaining an emphasis on simplicity, automation, and reproducibility.