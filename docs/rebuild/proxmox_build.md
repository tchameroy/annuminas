# Proxmox Installation

## Purpose

This document outlines the installation process used to deploy Proxmox VE on the Annuminas hypervisor, **Moria**.

The installation itself is intentionally minimal. The majority of the platform configuration is performed after installation using Infrastructure as Code and is documented separately.

Storage configuration is documented in `proxmox_storage.md`.

---

# Installation Media

The Proxmox VE ISO was downloaded directly from the official Proxmox website.

A bootable USB installation drive was created using **balenaEtcher (Etcher)**.

The installation media was then used to boot the system and install Proxmox VE onto the Kingston 120 GB SSD.

The specific utility used to create the bootable USB is not critical to the rebuild process. Etcher was selected because it provides a simple, reliable, and cross platform method for writing bootable installation media.

---

# Installation

The installation was performed interactively using the Proxmox installer.

Installation target:

* Kingston SSD
* 120 GB

No custom partitioning was performed during installation.

The remaining SSDs were intentionally left untouched until after the operating system installation was complete.

---

# Initial Configuration

During installation, the following information was configured:

* Hostname: `moria`
* Static management IP address
* Gateway
* DNS server
* Root password

No virtual machines or storage pools were created during the installation process.

---

# Post Installation

After the initial installation completed:

1. Log into the Proxmox web interface.
2. Verify networking and host accessibility.
3. Configure storage as documented in `proxmox_storage.md`.
4. Execute the Proxmox build playbook.
5. Create the Proxmox API token.
6. Continue platform configuration using the remaining Ansible playbooks.

---

# Proxmox Build

After the operating system installation and storage provisioning have been completed, the host is configured using Ansible.

The build process prepares a freshly installed Proxmox host for ongoing management through Infrastructure as Code.

The build playbook performs the following tasks:

* Configures the Proxmox package repositories.
* Disables the enterprise repositories.
* Enables the no subscription repository.
* Installs the minimum required management packages.
* Creates the `strider` Linux management account.
* Installs the configured SSH public key.
* Grants passwordless sudo access.
* Creates the `strider@pve` Proxmox user.
* Grants the `Administrator` role to the Proxmox user.

Because the host has not yet been configured for SSH key authentication, the build playbook authenticates using the Proxmox root account. The root password is stored securely using Ansible Vault and supplied through the `proxmox_root_password` variable.

From the `ansible` directory, execute:

```bash
ansible-playbook proxmox_build.yaml
```

After the playbook completes successfully, verify SSH access using the `strider` account:

```bash
ssh strider@moria
```

Verify administrative access:

```bash
sudo whoami
```

Expected output:

```text
root
```

The build playbook is idempotent and may be safely executed multiple times. Existing repositories, packages, users, and permissions will be verified rather than recreated.

Once the build process has completed successfully, all future Ansible playbooks should connect using the `strider` account.

---

# Proxmox API Token

The Proxmox API token is intentionally created manually.

Unlike most platform configuration, the API token secret is only displayed once during creation. Automating token creation would require exposing the secret during playbook execution or capturing it from task output.

To avoid exposing long lived credentials, the API token is created manually after the build playbook completes.

Steps:

1. Open the Proxmox web interface.
2. Navigate to **Datacenter → Permissions → API Tokens**.
3. Select the `strider@pve` user.
4. Create a new API token.
5. Copy the token secret immediately.
6. Store the token secret using Ansible Vault.
7. Configure Ansible to use the vaulted token for all future Proxmox API operations.

The `proxmox_build` playbook intentionally does not create or manage API tokens. Existing API tokens remain valid when the playbook is rerun.

---

# Automation Decision

The Proxmox operating system installation is intentionally not automated.

Installing the operating system is an infrequent task that typically occurs only when replacing hardware or performing a complete rebuild of the hypervisor.

Automating the installation would require maintaining custom installation media, unattended installation files, or network boot infrastructure. For a process that may only occur every several years, the additional complexity does not provide enough long term value.

Once Proxmox has been installed, storage has been configured, the build playbook has completed successfully, and the Proxmox API token has been created, all remaining platform management should be performed through Infrastructure as Code.

---

# Future Considerations

Future rebuilds should continue to follow this process unless the installation frequency or hardware standardization changes enough to justify an automated installation workflow.

The focus of automation efforts should remain on the ongoing management and provisioning of infrastructure rather than the operating system installation itself.
