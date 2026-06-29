resource "kubernetes_secret" "ambient_weather_exporter" {
  metadata {
    name      = "ambient-weather-exporter"
    namespace = var.namespace
  }

  data = {
    AMBIENT_APPLICATION_KEY = var.ambient_application_key
    AMBIENT_API_KEY         = var.ambient_api_key
  }

  type = "Opaque"
}

resource "kubernetes_deployment" "ambient_weather_exporter" {
  metadata {
    name      = "ambient-weather-exporter"
    namespace = var.namespace

    labels = {
      app = "ambient-weather-exporter"
    }
  }

  spec {
    replicas = 1

    selector {
      match_labels = {
        app = "ambient-weather-exporter"
      }
    }

    template {
      metadata {
        labels = {
          app = "ambient-weather-exporter"
        }
      }

      spec {
        container {
          name  = "ambient-weather-exporter"
          image = var.image

          port {
            name           = "http"
            container_port = 8000
          }

          env {
            name  = "POLL_INTERVAL_SECONDS"
            value = "60"
          }

          env {
            name  = "METRICS_PORT"
            value = "8000"
          }
          env {
            name  = "AMBIENT_SENSOR_OUTDOOR_NAME"
            value = var.sensor_outdoor_name
          }

          env {
            name  = "AMBIENT_SENSOR_IN_NAME"
            value = var.sensor_in_name
          }

          env {
            name  = "AMBIENT_SENSOR_1_NAME"
            value = var.sensor_1_name
          }

          env {
            name  = "AMBIENT_SENSOR_2_NAME"
            value = var.sensor_2_name
          }

          env {
            name  = "AMBIENT_SENSOR_3_NAME"
            value = var.sensor_3_name
          }

          env {
            name  = "AMBIENT_SENSOR_4_NAME"
            value = var.sensor_4_name
          }

          env {
            name  = "AMBIENT_SENSOR_5_NAME"
            value = var.sensor_5_name
          }

          env {
            name  = "AMBIENT_SENSOR_6_NAME"
            value = var.sensor_6_name
          }

          env {
            name  = "AMBIENT_SENSOR_7_NAME"
            value = var.sensor_7_name
          }

          env {
            name  = "AMBIENT_SENSOR_8_NAME"
            value = var.sensor_8_name
          }

          env_from {
            secret_ref {
              name = kubernetes_secret.ambient_weather_exporter.metadata[0].name
            }
          }
        }
      }
    }
  }
}

resource "kubernetes_service" "ambient_weather_exporter" {
  metadata {
    name      = "ambient-weather-exporter"
    namespace = var.namespace

    labels = {
      app = "ambient-weather-exporter"
    }
  }

  spec {
    selector = {
      app = "ambient-weather-exporter"
    }

    port {
      name        = "http"
      port        = 8000
      target_port = "http"
    }
  }
}

resource "kubernetes_manifest" "ambient_weather_exporter_servicemonitor" {
  manifest = {
    apiVersion = "monitoring.coreos.com/v1"
    kind       = "ServiceMonitor"

    metadata = {
      name      = "ambient-weather-exporter"
      namespace = var.namespace

      labels = {
        release = "kube-prometheus-stack"
      }
    }

    spec = {
      selector = {
        matchLabels = {
          app = "ambient-weather-exporter"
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