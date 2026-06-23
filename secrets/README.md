# Secrets

This directory contains secrets used by Citadel. Actual secret files are intentionally excluded from Git and should never be committed.

## Layout

```text
secrets/
├── README.md
├── proxmox-exporter.example.yaml
├── grafana-admin.example.yaml
└── smtp.example.yaml
```

Copy the example files and populate them with your own values:

```bash
cp proxmox-exporter.example.yaml proxmox-exporter.yaml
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
proxmox_exporter_token: my-secret-token
```

Encrypt it in place:

```bash
sops -e -i proxmox-exporter.yaml
```

The file will remain YAML, but secret values will be encrypted.

## Editing an Encrypted File

Open a file for editing:

```bash
sops proxmox-exporter.yaml
```

SOPS decrypts the file into your editor and automatically re-encrypts it when you save and exit.

## Viewing a Decrypted File

```bash
sops -d proxmox-exporter.yaml
```

## Git

Only `.example.yaml` files are tracked by Git.

Actual secret files are ignored:

```text
proxmox-exporter.yaml
grafana-admin.yaml
smtp.yaml
```

Never commit unencrypted secrets.

## Backup

Back up:

```text
~/.config/sops/age/keys.txt
```

to a secure location. This private key is required to decrypt all Citadel secrets.