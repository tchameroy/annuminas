locals {
  cluster_name = "palantir"

  grafana = {
    chart_version = "9.3.0"
    app_version   = "12.3.1"
    storage_size  = "10Gi"
    service_type  = "NodePort"
    node_port     = 30080
  }
}