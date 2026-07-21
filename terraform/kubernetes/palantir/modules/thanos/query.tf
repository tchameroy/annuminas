resource "kubernetes_deployment_v1" "query" {
  metadata {
    name      = local.query_name
    namespace = var.namespace

    labels = merge(local.common_labels, {
      component = "query"
    })
  }

  spec {
    replicas = 1

    selector {
      match_labels = {
        app       = "thanos"
        component = "query"
      }
    }

    template {
      metadata {
        labels = {
          app       = "thanos"
          component = "query"
        }
      }

      spec {
        container {
          name  = "query"
          image = local.image

          args = [
            "query",
            "--http-address=0.0.0.0:${local.http_port}",
            "--grpc-address=0.0.0.0:${local.grpc_port}",

            # Live data from the Prometheus Thanos sidecar.
            "--endpoint=dnssrv+_grpc._tcp.kube-prometheus-stack-thanos-discovery.${var.namespace}.svc.cluster.local",

            # Historical data from object storage.
            "--endpoint=dnssrv+_grpc._tcp.${local.store_gateway_name}.${var.namespace}.svc.cluster.local",

            "--query.auto-downsampling",
            "--query.replica-label=prometheus_replica",
          ]

          port {
            name           = "grpc"
            container_port = local.grpc_port
            protocol       = "TCP"
          }

          port {
            name           = "http"
            container_port = local.http_port
            protocol       = "TCP"
          }

          resources {
            requests = {
              cpu    = "50m"
              memory = "128Mi"
            }

            limits = {
              cpu    = "500m"
              memory = "512Mi"
            }
          }

          readiness_probe {
            http_get {
              path = "/-/ready"
              port = "http"
            }

            initial_delay_seconds = 5
            period_seconds        = 10
            timeout_seconds       = 3
            failure_threshold     = 6
          }

          liveness_probe {
            http_get {
              path = "/-/healthy"
              port = "http"
            }

            initial_delay_seconds = 15
            period_seconds        = 20
            timeout_seconds       = 3
            failure_threshold     = 6
          }
        }
      }
    }
  }
}

resource "kubernetes_service_v1" "query" {
  metadata {
    name      = local.query_name
    namespace = var.namespace

    labels = {
      app       = "thanos"
      component = "query"
    }
  }

  spec {
    selector = {
      app       = "thanos"
      component = "query"
    }

    port {
      name        = "grpc"
      port        = local.grpc_port
      target_port = "grpc"
      protocol    = "TCP"
    }

    port {
      name        = "http"
      port        = local.http_port
      target_port = "http"
      protocol    = "TCP"
    }

    type = "ClusterIP"
  }
}

resource "kubernetes_manifest" "query_service_monitor" {
  manifest = {
    apiVersion = "monitoring.coreos.com/v1"
    kind       = "ServiceMonitor"

    metadata = {
      name      = local.query_name
      namespace = var.namespace

      labels = {
        release = "kube-prometheus-stack"
      }
    }

    spec = {
      selector = {
        matchLabels = {
          app       = "thanos"
          component = "query"
        }
      }

      namespaceSelector = {
        matchNames = [var.namespace]
      }

      endpoints = [
        {
          port     = "http"
          path     = "/metrics"
          interval = local.metrics_interval
        }
      ]
    }
  }

  depends_on = [
    kubernetes_service_v1.query
  ]
}