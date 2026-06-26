resource "kubernetes_secret" "proxmox_exporter_config" {
  metadata {
    name      = "proxmox-exporter-config"
    namespace = "palantir"
  }

  data = {
    "pve.yml" = yamlencode({
      default = {
        user        = "prometheus@pve"
        token_name  = "pve-exporter"
        token_value = data.sops_file.proxmox_exporter.data["token_value"]
        verify_ssl  = false
      }
    })
  }

  type = "Opaque"
}

resource "kubernetes_deployment" "proxmox_exporter" {
  metadata {
    name      = "proxmox-exporter"
    namespace = "palantir"

    labels = {
      app = "proxmox-exporter"
    }
  }

  spec {
    replicas = 1

    selector {
      match_labels = {
        app = "proxmox-exporter"
      }
    }

    template {
      metadata {
        labels = {
          app = "proxmox-exporter"
        }
      }

      spec {
        container {
          name  = "proxmox-exporter"
          image = "prompve/prometheus-pve-exporter:latest"

          port {
            name           = "http"
            container_port = 9221
          }

          volume_mount {
            name       = "config"
            mount_path = "/etc/prometheus/pve.yml"
            sub_path   = "pve.yml"
            read_only  = true
          }
        }

        volume {
          name = "config"

          secret {
            secret_name = kubernetes_secret.proxmox_exporter_config.metadata[0].name
          }
        }
      }
    }
  }
}

resource "kubernetes_service" "proxmox_exporter" {
  metadata {
    name      = "proxmox-exporter"
    namespace = "palantir"

    labels = {
      app = "proxmox-exporter"
    }
  }

  spec {
    selector = {
      app = "proxmox-exporter"
    }

    port {
      name        = "http"
      port        = 9221
      target_port = "http"
    }
  }
}

resource "kubernetes_manifest" "proxmox_exporter_servicemonitor" {
  manifest = {
    apiVersion = "monitoring.coreos.com/v1"
    kind       = "ServiceMonitor"

    metadata = {
      name      = "proxmox-exporter"
      namespace = "palantir"

      labels = {
        release = "kube-prometheus-stack"
      }
    }

    spec = {
      selector = {
        matchLabels = {
          app = "proxmox-exporter"
        }
      }

      endpoints = [
        {
          port     = "http"
          interval = "30s"
          path     = "/pve"

          params = {
            target = [
              "${var.proxmox_host}:8006"
            ]
          }
        }
      ]
    }
  }
}