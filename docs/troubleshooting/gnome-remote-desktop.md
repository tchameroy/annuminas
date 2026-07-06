# GNOME Remote Desktop

## Symptoms

- `grdctl rdp set-credentials` hangs
- GNOME Settings freezes when editing RDP credentials
- `secret-tool` hangs
- Journal contains:

```
couldn't initialize slot with master password
```

## Cause

Corrupted GNOME Login keyring.

## Resolution

Move the keyrings out of the way:

```bash
mkdir -p ~/keyring-backup
mv ~/.local/share/keyrings/* ~/keyring-backup/