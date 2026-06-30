# Tailscale

## Overview

Tailscale provides secure remote connectivity to the Annuminas infrastructure without exposing services directly to the public Internet.

The goal of this deployment is to allow full management of the lab from anywhere while preserving the existing network architecture. Rather than replacing existing infrastructure services such as DNS, Tailscale functions solely as a secure transport layer into the home network.

## Objectives

- Secure remote access to all infrastructure hosts
- Preserve existing management workflows
- Continue using static LAN IP addresses for Ansible and Terraform
- Continue using the existing `.ennor` DNS namespace
- Avoid exposing management interfaces to the public Internet
- Fully automate deployment with Ansible

## Architecture

```
                Internet
                    │
            Tailscale Tailnet
                    │
      ┌─────────────┴─────────────┐
      │                           │
  MacBook                    Mobile Devices
      │
      │
    Moria
(Subnet Router)
      │
192.168.0.0/24
      │
   UDM Pro
(DNS / Gateway)
      │
      ├── Moria
      ├── Palantir
      └── Henneth
```

## Design Decisions

### Transport

Tailscale is responsible only for secure transport.

It is intentionally not used as:

- DNS
- Service discovery
- Device inventory
- Configuration management

Those responsibilities remain with existing infrastructure.

### DNS

The UDM Pro remains the authoritative DNS server for the lab.

The existing `.ennor` domain continues to be used both locally and remotely.

Examples:

```
https://moria.ennor:8006
http://palantir.ennor:30080
ssh strider@palantir
```

No duplicate DNS records are maintained within Tailscale.

### Subnet Routing

Moria advertises:

```
192.168.0.0/24
```

This allows remote clients to:

- Reach LAN IP addresses directly
- Continue using existing Ansible inventories
- Continue using existing Terraform configurations
- Reach the UDM Pro DNS server

As a result, no changes were required to existing infrastructure automation.

### Host Enrollment

Hosts are enrolled using reusable Tailscale authentication keys stored within Ansible Vault.

The current workflow is:

1. Ansible installs Tailscale
2. Host joins the tailnet
3. Device is manually approved within the Tailscale admin console

Manual approval is currently intentional to prevent accidental enrollment of unintended hosts.

### Current Hosts

| Host | Role | Tailscale |
|------|------|-----------|
| Moria | Proxmox Hypervisor / Subnet Router | Yes |
| Palantir | Kubernetes Node | Yes |
| Henneth | Management Workstation | Yes |
| MacBook | Primary Administration Client | Yes |
| Mobile Devices | Remote Access | Yes |

## Ansible

Deployment is managed through the dedicated `tailscale` role.

Current responsibilities include:

- Install Tailscale
- Configure official package repository
- Start and enable `tailscaled`
- Join the tailnet
- Configure subnet routing when enabled
- Configure IP forwarding when required

Subnet routing is controlled through host variables.

Example:

```yaml
tailscale_advertise_routes:
  - 192.168.0.0/24
```

## Current Limitations

- Device approval is manual
- Route approval is manual
- ACLs have not yet been implemented
- Device tags are not yet used
- Tailscale SSH is not enabled
- Exit nodes are not configured

## Future Enhancements

- Grafana dashboards
- Tailscale metrics exporter

## Validation

The deployment has been validated from an external network.

Verified functionality:

- SSH to all hosts
- Proxmox management
- Grafana access
- Ansible execution
- Terraform connectivity
- Existing `.ennor` DNS resolution
- Direct access to existing LAN IP addresses

No changes were required to existing Ansible inventories or Terraform configurations.