locals {
  cluster_name = "palantir"
}

variable "proxmox_host" {
  type        = string
  description = "Proxmox API host or IP used by the Proxmox exporter."
  default     = "192.168.0.49"
}