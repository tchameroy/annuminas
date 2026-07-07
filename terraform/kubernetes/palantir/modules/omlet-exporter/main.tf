resource "kubernetes_secret" "omlet_exporter" {
  metadata {
    name      = "omlet-exporter"
    namespace = var.namespace
  }

  data = {
    OMLET_API_KEY = var.omlet_api_key
  }
}

resource "kubernetes_deployment" "omlet_exporter" {
  metadata {
    name      = "omlet-exporter"
    namespace = var.namespace

    labels = {
      app = "omlet-exporter"
    }
  }

  spec {
    replicas = 1

    selector {
      match_labels = {
        app = "omlet-exporter"
      }
    }

    template {
      metadata {
        labels = {
          app = "omlet-exporter"
        }
      }

      spec {
        container {
          name  = "omlet-exporter"
          image = var.image

          port {
            name           = "metrics"
            container_port = 8000
          }

          env_from {
            secret_ref {
              name = kubernetes_secret.omlet_exporter.metadata[0].name
            }
          }

          env {
            name  = "EXPORTER_PORT"
            value = "8000"
          }

          env {
            name  = "POLL_INTERVAL_SECONDS"
            value = var.poll_interval_seconds
          }
        }
      }
    }
  }
}

resource "kubernetes_service" "omlet_exporter" {
  metadata {
    name      = "omlet-exporter"
    namespace = var.namespace

    labels = {
      app = "omlet-exporter"
    }
  }

  spec {
    selector = {
      app = "omlet-exporter"
    }

    port {
      name        = "metrics"
      port        = 8000
      target_port = 8000
    }

    type = "ClusterIP"
  }
}

resource "kubernetes_manifest" "omlet_exporter_service_monitor" {
  manifest = {
    apiVersion = "monitoring.coreos.com/v1"
    kind       = "ServiceMonitor"

    metadata = {
      name      = "omlet-exporter"
      namespace = var.namespace

      labels = {
        release = "kube-prometheus-stack"
      }
    }

    spec = {
      selector = {
        matchLabels = {
          app = "omlet-exporter"
        }
      }

      endpoints = [
        {
          port     = "metrics"
          path     = "/metrics"
          interval = "60s"
        }
      ]
    }
  }
}