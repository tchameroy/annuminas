resource "kubernetes_secret" "weather_adapter" {
  metadata {
    name      = "weather-adapter"
    namespace = var.namespace
  }

  data = {
    NWS_FORECAST_URL = var.nws_forecast_url
  }

  type = "Opaque"
}

resource "kubernetes_deployment" "weather_adapter" {
  metadata {
    name      = "weather-adapter"
    namespace = var.namespace

    labels = {
      app = "weather-adapter"
    }
  }

  spec {
    replicas = 1

    selector {
      match_labels = {
        app = "weather-adapter"
      }
    }

    template {
      metadata {
        labels = {
          app = "weather-adapter"
        }
      }

      spec {
        container {
          name              = "weather-adapter"
          image             = var.image
          image_pull_policy = "Always"

          port {
            name           = "http"
            container_port = 8000
          }

          env {
            name  = "CACHE_TTL_MINUTES"
            value = var.cache_ttl_minutes
          }

          env_from {
            secret_ref {
              name = kubernetes_secret.weather_adapter.metadata[0].name
            }
          }

          readiness_probe {
            http_get {
              path = "/healthz"
              port = "http"
            }

            initial_delay_seconds = 5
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
      }
    }
  }
}

resource "kubernetes_service" "weather_adapter" {
  metadata {
    name      = "weather-adapter"
    namespace = var.namespace

    labels = {
      app = "weather-adapter"
    }
  }

  spec {
    type = "NodePort"

    selector = {
      app = "weather-adapter"
    }

    port {
      name        = "http"
      port        = 8000
      target_port = "http"
      node_port   = 30101
    }
  }
}

resource "kubernetes_manifest" "weather_adapter_servicemonitor" {
  manifest = {
    apiVersion = "monitoring.coreos.com/v1"
    kind       = "ServiceMonitor"

    metadata = {
      name      = "weather-adapter"
      namespace = var.namespace

      labels = {
        release = "kube-prometheus-stack"
      }
    }

    spec = {
      selector = {
        matchLabels = {
          app = "weather-adapter"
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