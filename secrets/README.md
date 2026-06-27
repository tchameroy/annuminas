# Secrets

This directory contains secrets used by Annuminas. Actual secret files are intentionally excluded from Git and should never be committed.

## Layout

```text
secrets/
├── README.md
├── .sops.example.yaml
├── proxmox-exporter.example.yaml
├── grafana.example.yaml
└── smtp.example.yaml
```

Copy the example files and populate them with your own values:

```bash
cp grafana.example.yaml grafana.yaml
```

## Installing SOPS

### macOS

```bash
brew install sops age
```

## Generating an age key

Create a key directory:

```bash
mkdir -p ~/.config/sops/age
```

Generate a key:

```bash
age-keygen -o ~/.config/sops/age/keys.txt
```

The output will include your public key:

```text
Public key: age1xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

Keep the private key file safe:

```text
~/.config/sops/age/keys.txt
```

Losing this file means losing the ability to decrypt your secrets.

## Configure SOPS

Copy the example file:

```bash
cp ../.sops.example.yaml ../.sops.yaml
```

Replace the public key in `.sops.yaml` with the one generated above.

## Encrypting a Secret File

Create or edit a plaintext file:

```yaml
admin_password: my-secret-password
```

Encrypt it in place:

```bash
sops -e -i grafana.yaml
```

The file will remain YAML, but secret values will be encrypted.

## Editing an Encrypted File

Open a file for editing:

```bash
sops grafana.yaml
```

SOPS decrypts the file into your editor and automatically re-encrypts it when you save and exit.

## Viewing a Decrypted File

```bash
sops -d grafana.yaml
```

## Git

Example files are tracked by Git to document the expected file structure.

Actual secret files are intentionally excluded from version control, even when encrypted:

```text
grafana.yaml
proxmox-exporter.yaml
smtp.yaml
```

This repository intentionally does not store secrets in Git. Secret files should exist only on trusted development machines.

Never commit plaintext or encrypted secrets.

## Backup

Back up:

```text
~/.config/sops/age/keys.txt
```

to a secure location. This private key is required to decrypt all Annuminas secrets.
