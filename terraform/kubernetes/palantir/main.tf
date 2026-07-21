module "grafana" {
  source = "./modules/grafana"

  namespace      = kubernetes_namespace.palantir.metadata[0].name
  admin_password = data.sops_file.grafana.data["admin_password"]
}

module "kube_prometheus_stack" {
  source = "./modules/kube-prometheus-stack"

  namespace = kubernetes_namespace.palantir.metadata[0].name

  thanos_object_store_access_key = data.sops_file.seaweedfs.data["access_key"]
  thanos_object_store_secret_key = data.sops_file.seaweedfs.data["secret_key"]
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

  sensor_outdoor_name = "outdoor"
  sensor_in_name      = "indoor"
  sensor_1_name       = "chicken_coop"
  sensor_3_name       = "shop"
  sensor_4_name       = "chicken_run"
}

module "omlet_exporter" {
  source = "./modules/omlet-exporter"

  namespace     = kubernetes_namespace.palantir.metadata[0].name
  omlet_api_key = data.sops_file.omlet_exporter.data["api_key"]
}

module "unifi_protect_snapshot" {
  source = "./modules/unifi-protect-snapshot"

  namespace = kubernetes_namespace.palantir.metadata[0].name

  camera_config_file = "${path.module}/../../../services/unifi-protect-snapshot/config/cameras.yaml"

  unifi_host     = "unifi.ennor"
  unifi_username = data.sops_file.unifi_protect_snapshot.data["username"]
  unifi_password = data.sops_file.unifi_protect_snapshot.data["password"]

  depends_on = [
    module.kube_prometheus_stack
  ]
}

module "weather_adapter" {
  source = "./modules/weather-adapter"

  namespace = kubernetes_namespace.palantir.metadata[0].name

  nws_forecast_url = data.sops_file.weather_adapter.data["nws_forecast_url"]

  depends_on = [
    module.kube_prometheus_stack
  ]
}

module "seaweedfs" {
  source = "./modules/seaweedfs"

  namespace = kubernetes_namespace.palantir.metadata[0].name

  access_key = data.sops_file.seaweedfs.data["access_key"]
  secret_key = data.sops_file.seaweedfs.data["secret_key"]

  depends_on = [
    module.kube_prometheus_stack
  ]
}

module "thanos" {
  source = "./modules/thanos"

  namespace            = kubernetes_namespace.palantir.metadata[0].name
  objstore_secret_name = module.kube_prometheus_stack.thanos_objstore_secret_name

  depends_on = [
    module.kube_prometheus_stack,
    module.seaweedfs,
  ]
}