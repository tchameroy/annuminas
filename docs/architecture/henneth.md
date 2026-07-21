# Henneth

## Overview

Henneth is the presentation layer of Annuminas.

Its purpose is to provide a dedicated, always-available household observability display that surfaces the most important information about the home, infrastructure, weather, and chicken coop in a format that is easily understood by technical and non-technical users alike.

Unlike Palantir, which is responsible for collecting, storing, and serving observability data, Henneth is responsible only for presenting that information.

The design goal is for Henneth to behave like an appliance rather than a traditional desktop computer.

The operating system and desktop environment exist only to support presentation and remote administration. User interaction should occur through the dashboard itself rather than the underlying desktop whenever possible.

## Naming

**Henneth** is Sindarin for "window."

Within Annuminas, Henneth serves as the window through which the household views the state of the realm.

As an added bonus, the name also serves as a subtle nod to one of the primary motivations behind the project: monitoring the chicken coop.

---

# Design Goals

* Appliance-like user experience
* Zero interaction required after provisioning
* Fully reproducible via Ansible
* Disposable hardware with no irreplaceable state
* Automatically recover from failures
* No keyboard or mouse required after initial installation
* Family friendly and glanceable
* Expandable through future automation

---

# Hardware

## Display

| Component | Details |
| ---------- | ------- |
| Model | Samsung ViewFinity S5 |
| Size | 34" Ultrawide |
| Resolution | 3440 x 1440 |
| Refresh Rate | 100 Hz |
| Mounting | Portrait orientation (planned) |
| Connection | DisplayPort |

### Rationale

The ultrawide monitor provides significantly more vertical space when rotated into portrait orientation than a conventional display.

This allows numerous dashboard sections to remain visible simultaneously without scrolling while maintaining a clean, readable layout.

---

## Compute

| Component | Details |
| --------- | ------- |
| Model | HP EliteDesk 800 G4 Mini |
| CPU | Intel Core i5-8500T |
| Cores | 6 |
| Memory | 16 GB DDR4 |
| Storage | 256 GB NVMe SSD |
| Networking | Integrated Wi-Fi + Bluetooth |
| Operating System | Ubuntu Desktop 24.04 LTS |

### Rationale

A refurbished enterprise mini PC was selected instead of a Raspberry Pi because it provides:

* Native x86 Linux support
* Enterprise reliability
* NVMe storage
* Greater compute headroom
* Long-term flexibility
* Better browser performance
* Standard Linux package ecosystem

---

# Architecture

```
                 Annuminas
                      │
        ┌─────────────┴─────────────┐
        │                           │
    Palantir                    Henneth
        │                           │
 Prometheus                    Chromium
 Grafana                      AirPlay
 Exporters                 Local Services
 Alerting                  Presentation
```

Palantir owns observability.

Henneth owns presentation.

No observability data should originate from Henneth.

---

# Configuration Management

Henneth is intended to be completely managed by Ansible.

No manual configuration should exist outside of the operating system installation.

Ansible is considered the source of truth for Henneth. Manual configuration should be treated as temporary until incorporated into the Henneth role.

If Henneth fails, replacement hardware should be able to be rebuilt from scratch by executing the Henneth playbook.

Future repository structure:

```
ansible/
├── inventory/
├── playbooks/
│   └── henneth.yml
└── roles/
    └── henneth/
```

The Henneth role should own all configuration specific to the display.

---

# Remote Management

Henneth is designed to be fully manageable without physical interaction after initial provisioning.

Primary management interfaces:

* Tailscale
* SSH
* GNOME Remote Desktop (RDP)

The system should never require a keyboard or mouse following operating system installation unless recovering from hardware failure or performing BIOS configuration.

---

# Desired Configuration

## Current

The Henneth role currently configures:

* SSH
* Tailscale
* Automatic login
* GNOME Remote Desktop
* Screen lock disabled
* Idle timeout disabled
* Suspend disabled
* Hibernate disabled
* Hybrid sleep disabled

## Future

The Henneth role will eventually configure:

* Chromium
* Chromium kiosk mode
* Portrait display rotation
* Display power scheduling
* AirPlay receiver
* Browser watchdog
* Automatic updates
* System health monitoring
* Logging

---

# Software Components

## Ubuntu

Ubuntu Desktop LTS serves as the operating system.

---

## Chromium

Chromium will run in kiosk mode.

Goals:

* Full screen
* No browser chrome
* Automatic launch
* Automatic restart after crash
* Automatic reload after reboot

---

## AirPlay

Provide AirPlay capability for temporary screen sharing from macOS or iOS devices.

The dashboard should automatically resume once AirPlay ends.

---

## Local Services

Future helper services may include:

* Camera snapshot cache
* Weather cache
* Notification API
* Overlay controller
* Dashboard watchdog

---

# Dashboard Philosophy

The dashboard should answer the most important household questions within a few seconds.

Primary goals:

* Current weather
* Incoming weather
* Chicken coop health
* Coop door status
* Live camera snapshots
* Internet status
* Infrastructure health

Detailed engineering metrics remain available in Grafana but should not dominate the primary household display.

---

# Version Roadmap

## Version 1

### Goal

Establish a reliable, appliance-like dashboard.

### Completed

* Ubuntu Desktop
* SSH
* Tailscale
* Ansible provisioning
* GNOME Remote Desktop
* Automatic login
* Screen lock disabled
* Idle timeout disabled
* Suspend disabled
* Hibernate disabled
* Hybrid sleep disabled

### Remaining

* Chromium kiosk
* Portrait orientation
* Grafana dashboard
* Automatic browser restart
* Display power scheduling

---

## Version 2

### Goal

Introduce household awareness.

### Features

* Camera snapshot integration
* Weather radar
* Ambient Weather integration
* Door status visualization
* Multi-page dashboard rotation
* Local helper services

---

## Version 3

### Goal

Context-aware presentation.

### Features

* Doorbell takeover
* Severe weather takeover
* AirPlay support
* Grafana alert overlays
* Coop alerts
* Presence-aware display
* Dynamic dashboard switching
* Event-driven notifications

---

# Future Ideas

## Display

* Wake automatically when important events occur
* Sleep automatically overnight
* Automatic brightness adjustments
* Seasonal schedules

---

## Integrations

* Home Assistant
* Omlet Door
* Ambient Weather
* Ubiquiti Protect
* Grafana Webhooks
* MQTT

---

## Presentation

Potential future overlays:

* Doorbell camera
* Severe weather warning
* Internet outage
* Coop door left open
* Critical infrastructure alerts

---

# Guiding Principles

* Infrastructure as Code
* Disposable hardware
* Zero manual configuration
* Appliance-first experience
* Household focused
* Highly observable
* Easily reproducible
* Remote-first administration
* Extensible over time