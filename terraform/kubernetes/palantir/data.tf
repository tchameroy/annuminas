data "sops_file" "proxmox_exporter" {
  source_file = "${path.module}/../../../secrets/proxmox-exporter.yaml"
}