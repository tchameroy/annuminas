module "grafana" {
  source = "./modules/grafana"

  namespace = kubernetes_namespace.palantir.metadata[0].name
  admin_password = data.sops_file.grafana.data["admin_password"]
}

module "kube_prometheus_stack" {
  source = "./modules/kube-prometheus-stack"

  namespace = kubernetes_namespace.palantir.metadata[0].name
}

module "proxmox_exporter" {
  source = "./modules/proxmox-exporter"

  namespace    = kubernetes_namespace.palantir.metadata[0].name
  proxmox_host = var.proxmox_host
  token_value  = data.sops_file.proxmox_exporter.data["token_value"]

  depends_on = [
    module.kube_prometheus_stack
  ]
}

module "ambient_weather_exporter" {
  source = "./modules/ambient-weather-exporter"

  namespace               = kubernetes_namespace.palantir.metadata[0].name
  ambient_application_key = data.sops_file.ambient_weather_exporter.data["application_key"]
  ambient_api_key         = data.sops_file.ambient_weather_exporter.data["api_key"]

  depends_on = [
    module.kube_prometheus_stack
  ]
}