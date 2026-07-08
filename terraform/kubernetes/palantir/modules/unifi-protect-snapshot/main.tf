resource "kubernetes_secret" "unifi_protect_snapshot" {
  metadata {
    name      = "unifi-protect-snapshot"
    namespace = var.namespace
  }

  data = {
    UNIFI_HOST     = var.unifi_host
    UNIFI_USERNAME = var.unifi_username
    UNIFI_PASSWORD = var.unifi_password
  }

  type = "Opaque"
}

resource "kubernetes_config_map" "unifi_protect_snapshot" {
  metadata {
    name      = "unifi-protect-snapshot"
    namespace = var.namespace
  }

  data = {
    "cameras.yaml" = file(var.camera_config_file)
  }
}

resource "kubernetes_persistent_volume_claim" "unifi_protect_snapshot" {
  metadata {
    name      = "unifi-protect-snapshot"
    namespace = var.namespace
  }
  wait_until_bound = false

  spec {
    access_modes = ["ReadWriteOnce"]

    resources {
      requests = {
        storage = var.storage_size
      }
    }
  }
}

resource "kubernetes_deployment" "unifi_protect_snapshot" {
  metadata {
    name      = "unifi-protect-snapshot"
    namespace = var.namespace

    labels = {
      app = "unifi-protect-snapshot"
    }
  }

  spec {
    replicas = 1

    selector {
      match_labels = {
        app = "unifi-protect-snapshot"
      }
    }

    template {
      metadata {
        labels = {
          app = "unifi-protect-snapshot"
        }
      }

      spec {
        container {
          name  = "unifi-protect-snapshot"
          image = var.image

          port {
            name           = "http"
            container_port = 8080
          }

          env {
            name  = "VERIFY_SSL"
            value = "false"
          }

          env {
            name  = "REFRESH_SECONDS"
            value = var.refresh_seconds
          }

          env {
            name  = "DATA_DIR"
            value = "/data"
          }

          env {
            name  = "CONFIG_PATH"
            value = "/config/cameras.yaml"
          }

          env_from {
            secret_ref {
              name = kubernetes_secret.unifi_protect_snapshot.metadata[0].name
            }
          }

          volume_mount {
            name       = "snapshot-data"
            mount_path = "/data"
          }

          volume_mount {
            name       = "camera-config"
            mount_path = "/config"
            read_only  = true
          }

          readiness_probe {
            http_get {
              path = "/healthz"
              port = "http"
            }

            initial_delay_seconds = 10
            period_seconds        = 30
          }

          liveness_probe {
            http_get {
              path = "/healthz"
              port = "http"
            }

            initial_delay_seconds = 30
            period_seconds        = 60
          }
        }

        volume {
          name = "snapshot-data"

          persistent_volume_claim {
            claim_name = kubernetes_persistent_volume_claim.unifi_protect_snapshot.metadata[0].name
          }
        }

        volume {
          name = "camera-config"

          config_map {
            name = kubernetes_config_map.unifi_protect_snapshot.metadata[0].name
          }
        }
      }
    }
  }
}

resource "kubernetes_service" "unifi_protect_snapshot" {
  metadata {
    name      = "unifi-protect-snapshot"
    namespace = var.namespace

    labels = {
      app = "unifi-protect-snapshot"
    }
  }

  spec {
    type = "NodePort"

    selector = {
      app = "unifi-protect-snapshot"
    }

    port {
      name        = "http"
      port        = 8080
      target_port = "http"
      node_port   = 30100
    }
  }
}

resource "kubernetes_manifest" "unifi_protect_snapshot_servicemonitor" {
  manifest = {
    apiVersion = "monitoring.coreos.com/v1"
    kind       = "ServiceMonitor"

    metadata = {
      name      = "unifi-protect-snapshot"
      namespace = var.namespace

      labels = {
        release = "kube-prometheus-stack"
      }
    }

    spec = {
      selector = {
        matchLabels = {
          app = "unifi-protect-snapshot"
        }
      }

      endpoints = [
        {
          port     = "http"
          interval = "60s"
          path     = "/metrics"
        }
      ]
    }
  }
}