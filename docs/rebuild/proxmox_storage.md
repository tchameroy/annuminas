# Proxmox Storage

## Purpose

This document defines the storage architecture for the Annuminas Proxmox host, **Moria**, and documents both the reasoning behind each storage decision and the process used to provision the storage during a complete rebuild.

Unlike most of the Annuminas platform, the initial storage configuration is intentionally performed manually because of the hardware specific nature of disk provisioning.

---

# Design Goals

The storage architecture is designed around the following goals:

* Keep the platform simple to understand and maintain.
* Protect long lived infrastructure from a single SSD failure.
* Provide a dedicated area for disposable experimentation.
* Support future hardware expansion.
* Prioritize Infrastructure as Code after the host storage has been established.
* Keep the rebuild process well documented.

---

# Hardware

| Device                    | Capacity | Purpose                    |
| ------------------------- | -------: | -------------------------- |
| Kingston SSD              |   120 GB | Proxmox operating system   |
| Samsung 970 EVO Plus NVMe |   500 GB | Primary mirrored datastore |
| WD Blue SSD               |   500 GB | Primary mirrored datastore |
| Samsung 840 EVO SSD       |   250 GB | Scratch datastore          |

---

# Storage Layout

## local

**Disk**

Kingston 120 GB SSD

**Purpose**

The `local` datastore is reserved for Proxmox management assets.

Contents include:

* Proxmox VE operating system
* ISO images
* Container templates
* Cloud images
* Snippets
* VM backups

Virtual machine disks should not be stored on this datastore.

---

## primary-zfs

**Configuration**

* Samsung 970 EVO Plus 500 GB
* WD Blue 500 GB
* ZFS Mirror
* Compression: `lz4`
* ashift: `12`
* Autotrim: Enabled

**Purpose**

Primary datastore for all persistent virtual machine disks.

Expected workloads include:

* Kubernetes
* Grafana
* Prometheus
* Alertmanager
* Exporters
* VictoriaMetrics (future)
* Long lived infrastructure services

Although mirroring the NVMe drive with a SATA SSD limits write performance to the slower device, the expected workloads are not disk throughput constrained. The additional resiliency was determined to provide greater value than operating the drives independently.

Approximately 500 GB of mirrored storage is expected to provide sufficient capacity for the foreseeable future.

---

## scratch-zfs

**Configuration**

* Samsung 840 EVO 250 GB
* Single disk ZFS pool
* Compression: `lz4`
* ashift: `12`
* Autotrim: Enabled

**Purpose**

Dedicated datastore for temporary and experimental workloads.

Typical uses include:

* Temporary virtual machines
* Operating system testing
* Kubernetes experimentation
* Proof of concept deployments
* Disposable infrastructure

Anything stored within `scratch-zfs` should be considered replaceable.

---

# Design Decisions

## Mirrored Primary Storage

Several storage layouts were considered before settling on the current design.

The primary datastore was configured as a mirrored ZFS pool using the two 500 GB SSDs for the following reasons:

* Approximately 500 GB of usable mirrored storage is sufficient for the current and anticipated workloads.
* The core observability platform is expected to become increasingly valuable to the household and should tolerate a single SSD failure.
* Long term storage requirements are expected to be driven primarily by environmental metrics rather than virtual machine storage.
* The expected workloads are not limited by disk throughput, making redundancy a more valuable tradeoff than maximizing write performance.
* A dedicated scratch datastore provides a safe location for experimentation without risking long lived infrastructure.

---

# Storage Provisioning

## Automation Decision

The initial storage configuration was intentionally performed manually through the Proxmox web interface rather than automated with Ansible.

While Annuminas emphasizes Infrastructure as Code wherever practical, automating host storage provisioning was determined to provide limited long term value.

Unlike operating system configuration or Kubernetes deployment, the physical storage layout of the host is expected to evolve over time. Drive models, capacities, quantities, and intended layouts may change as hardware is upgraded or replaced.

Automating this process would require making assumptions about hardware that may not remain valid during future rebuilds. Because storage provisioning is performed only during initial deployment or significant hardware changes, documenting the process provides greater value than introducing automation for an infrequently performed task.

Once the storage has been established, all remaining infrastructure should continue to be provisioned using Ansible, Terraform, and Kubernetes manifests.

---

## Provisioning Procedure

### Step 1: Wipe Existing Disks

Each reused data disk was wiped using the Proxmox web interface.

```text
Node
└── Disks
    └── Wipe Disk
```

A **Quick Wipe** was used to remove the existing partition tables and filesystem signatures from the previous Proxmox installation.

The Proxmox operating system disk was not modified.

---

### Step 2: Initialize Disks

After wiping, each data disk was initialized with a GPT partition table.

```text
Node
└── Disks
    └── Initialize Disk with GPT
```

This prepared each disk for creation of new ZFS pools.

---

### Step 3: Create ZFS Pools

The storage pools were then created through the Proxmox web interface.

```text
Node
└── Disks
    └── ZFS
        └── Create: ZFS
```

The resulting pools are:

| Pool          | Configuration                                                |
| ------------- | ------------------------------------------------------------ |
| `primary-zfs` | Mirrored Samsung 970 EVO Plus 500 GB and WD Blue 500 GB SSDs |
| `scratch-zfs` | Single Samsung 840 EVO 250 GB SSD                            |

Each pool was configured with:

* Compression: `lz4`
* ashift: `12`
* Autotrim: Enabled

After creation, Proxmox automatically added each ZFS pool as a datastore.

---

# Long Term Metrics

Long term metric retention is planned but intentionally deferred until the core observability platform has been rebuilt.

The initial deployment will use Prometheus for all metric storage while the platform is reconstructed.

A future iteration of Annuminas will introduce VictoriaMetrics as the long term metrics store using Prometheus `remote_write`.

The intended architecture is:

```text
                    Prometheus
                 Short Term Metrics
                        │
                        │ remote_write
                        ▼
                 VictoriaMetrics
        Long Term Environmental Metrics
```

This approach will allow operational metrics to maintain shorter retention periods while preserving years of weather and environmental history.

Examples of future retention goals include:

* Ambient Weather metrics: One year or longer
* Omlet metrics: Approximately 30 to 90 days
* Infrastructure and Kubernetes metrics: Operational retention based on platform requirements

---

# Future Considerations

Potential future enhancements include:

* Automated VM backup verification
* Off host backup storage
* Additional Proxmox nodes
* Network attached storage
* Shared Kubernetes storage
* Longhorn evaluation
* Ceph evaluation
* Additional NVMe storage

Storage decisions should continue to prioritize simplicity, maintainability, reproducibility, and intentional design over unnecessary complexity.
