locals {
  cluster_name = "palantir"

  grafana = {
    chart_version = "9.3.0"
    app_version   = "12.3.1"
    storage_size  = "10Gi"
    service_type  = "NodePort"
    node_port     = 30080
  }

  kube_prometheus_stack = {
    chart_version               = "86.2.3"
    prometheus_operator_version = "0.91.0"
    storage_size                = "20Gi"
    retention                   = "15d"
  }
}

variable "proxmox_host" {
  type        = string
  description = "Proxmox API host or IP used by the Proxmox exporter."
  default     = "192.168.0.30"
}