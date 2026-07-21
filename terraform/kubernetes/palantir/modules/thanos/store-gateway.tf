resource "kubernetes_persistent_volume_claim_v1" "store_gateway" {
  wait_until_bound = false

  metadata {
    name      = local.store_gateway_name
    namespace = var.namespace
  }

  spec {
    access_modes       = ["ReadWriteOnce"]
    storage_class_name = "local-path"

    resources {
      requests = {
        storage = local.store_gateway_storage_size
      }
    }
  }
}

resource "kubernetes_deployment_v1" "store_gateway" {
  metadata {
    name      = local.store_gateway_name
    namespace = var.namespace

    labels = merge(local.common_labels, {
      component = "store-gateway"
    })
  }

  spec {
    replicas = 1

    strategy {
      type = "Recreate"
    }

    selector {
      match_labels = {
        app       = "thanos"
        component = "store-gateway"
      }
    }

    template {
      metadata {
        labels = {
          app       = "thanos"
          component = "store-gateway"
        }
      }

      spec {
        container {
          name  = "store-gateway"
          image = local.image

          args = [
            "store",
            "--data-dir=/data",
            "--objstore.config-file=${local.objstore_mount_path}/${local.objstore_file}",
            "--http-address=0.0.0.0:${local.http_port}",
            "--grpc-address=0.0.0.0:${local.grpc_port}",
            "--index-cache-size=128MB",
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
              cpu    = "100m"
              memory = "256Mi"
            }

            limits = {
              cpu    = "1"
              memory = "1Gi"
            }
          }

          readiness_probe {
            http_get {
              path = "/-/ready"
              port = "http"
            }

            initial_delay_seconds = 10
            period_seconds        = 10
            timeout_seconds       = 3
            failure_threshold     = 12
          }

          liveness_probe {
            http_get {
              path = "/-/healthy"
              port = "http"
            }

            initial_delay_seconds = 30
            period_seconds        = 20
            timeout_seconds       = 3
            failure_threshold     = 6
          }

          volume_mount {
            name       = "data"
            mount_path = "/data"
          }

          volume_mount {
            name       = "objstore"
            mount_path = local.objstore_mount_path
            read_only  = true
          }
        }

        volume {
          name = "data"

          persistent_volume_claim {
            claim_name = kubernetes_persistent_volume_claim_v1.store_gateway.metadata[0].name
          }
        }

        volume {
          name = "objstore"

          secret {
            secret_name = var.objstore_secret_name
          }
        }
      }
    }
  }
}

resource "kubernetes_service_v1" "store_gateway" {
  metadata {
    name      = local.store_gateway_name
    namespace = var.namespace

    labels = {
      app       = "thanos"
      component = "store-gateway"
    }
  }

  spec {
    cluster_ip = "None"

    selector = {
      app       = "thanos"
      component = "store-gateway"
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
  }
}

resource "kubernetes_manifest" "store_gateway_service_monitor" {
  manifest = {
    apiVersion = "monitoring.coreos.com/v1"
    kind       = "ServiceMonitor"

    metadata = {
      name      = local.store_gateway_name
      namespace = var.namespace

      labels = {
        release = "kube-prometheus-stack"
      }
    }

    spec = {
      selector = {
        matchLabels = {
          app       = "thanos"
          component = "store-gateway"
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
    kubernetes_service_v1.store_gateway
  ]
}