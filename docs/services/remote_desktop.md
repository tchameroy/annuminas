# Remote Desktop

## Overview

Annuminas uses GNOME Remote Desktop (RDP) to provide remote administration of Henneth.

The goal is to allow complete management of the Henneth desktop without requiring a directly attached keyboard or mouse after initial operating system installation.

Remote Desktop presents the same desktop shown on the physical display. Local and remote users share the same session.

---

# Client

## macOS

Royal TSX

Royal TSX uses the FreeRDP engine and serves as the primary RDP client for Annuminas.

---

# Server

| Component | Value |
| --------- | ----- |
| Software | GNOME Remote Desktop |
| Protocol | RDP |
| Port | 3389 |
| Session Type | Shared desktop |
| Operating System | Ubuntu Desktop 24.04 LTS |

---

# Connectivity

Remote Desktop is intended to be accessed over the Tailscale network.

Direct LAN access is also supported when appropriate.

---

# Authentication

GNOME Remote Desktop maintains its own credentials.

These credentials are separate from:

* Linux user passwords
* SSH authentication
* Tailscale authentication

The credentials are configured with:

```bash
grdctl rdp set-credentials <username> <password>
```

---

# Provisioning

The Henneth Ansible role configures:

* GNOME Remote Desktop installation
* TLS certificate generation
* TLS configuration
* RDP enablement
* Remote control enablement
* User service startup
* Desktop configuration for unattended operation

Credentials are stored securely using Ansible Vault.

---

# Desktop Configuration

The Henneth role configures Henneth for unattended operation by:

* Automatic login
* Screen lock disabled
* Idle timeout disabled
* Suspend disabled
* Hibernate disabled
* Hybrid sleep disabled

This ensures the desktop remains continuously available for remote administration.

---

# Connecting

## Royal TSX

Create a new RDP connection.

Configure:

| Setting | Value |
| ------- | ----- |
| Protocol | RDP |
| Host | Henneth Tailscale IP or LAN IP |
| Port | 3389 |
| Username | Vault-managed RDP username |
| Password | Vault-managed RDP password |

No additional TLS configuration is required.