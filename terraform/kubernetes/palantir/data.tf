data "sops_file" "proxmox_exporter" {
  source_file = "${path.module}/../../../secrets/proxmox-exporter.yaml"
}

data "sops_file" "grafana" {
  source_file = "${path.module}/../../../secrets/grafana.yaml"
}

data "sops_file" "ambient_weather_exporter" {
  source_file = "${path.module}/../../../secrets/ambient-weather-exporter.yaml"
}

data "sops_file" "omlet_exporter" {
  source_file = "${path.module}/../../../secrets/omlet-exporter.yaml"
}

data "sops_file" "unifi_protect_snapshot" {
  source_file = "${path.module}/../../../secrets/unifi-protect-snapshot.yaml"
}

data "sops_file" "weather_adapter" {
  source_file = "${path.module}/../../../secrets/weather-adapter.yaml"
}

data "sops_file" "seaweedfs" {
  source_file = "${path.module}/../../../secrets/seaweedfs.yaml"
}