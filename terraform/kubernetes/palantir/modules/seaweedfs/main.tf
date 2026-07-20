resource "kubernetes_secret_v1" "seaweedfs" {
  metadata {
    name      = local.name
    namespace = var.namespace
  }

  data = {
    AWS_ACCESS_KEY_ID     = var.access_key
    AWS_SECRET_ACCESS_KEY = var.secret_key
  }

  type = "Opaque"
}

resource "kubernetes_persistent_volume_claim_v1" "seaweedfs" {
  wait_until_bound = false

  metadata {
    name      = local.name
    namespace = var.namespace
  }

  spec {
    access_modes       = ["ReadWriteOnce"]
    storage_class_name = "local-path"

    resources {
      requests = {
        storage = local.storage_size
      }
    }
  }
}

resource "kubernetes_deployment_v1" "seaweedfs" {
  metadata {
    name      = local.name
    namespace = var.namespace

    labels = {
      app = local.name
    }
  }

  spec {
    replicas = 1

    strategy {
      type = "Recreate"
    }

    selector {
      match_labels = {
        app = local.name
      }
    }

    template {
      metadata {
        labels = {
          app = local.name
        }
      }

      spec {
        container {
          name  = local.name
          image = local.image

          args = [
            "mini",
            "-dir=/data",
            "-ip=0.0.0.0",
            "-metricsPort=9327",
            "-metricsIp=0.0.0.0",
          ]

          env {
            name = "AWS_ACCESS_KEY_ID"

            value_from {
              secret_key_ref {
                name = kubernetes_secret_v1.seaweedfs.metadata[0].name
                key  = "AWS_ACCESS_KEY_ID"
              }
            }
          }

          env {
            name = "AWS_SECRET_ACCESS_KEY"

            value_from {
              secret_key_ref {
                name = kubernetes_secret_v1.seaweedfs.metadata[0].name
                key  = "AWS_SECRET_ACCESS_KEY"
              }
            }
          }

          env {
            name  = "S3_BUCKET"
            value = local.bucket_name
          }

          port {
            name           = "s3"
            container_port = 8333
          }

          port {
            name           = "master"
            container_port = 9333
          }

          port {
            name           = "volume"
            container_port = 9340
          }

          port {
            name           = "filer"
            container_port = 8888
          }

          port {
            name           = "metrics"
            container_port = 9327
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
            tcp_socket {
              port = "s3"
            }

            initial_delay_seconds = 10
            period_seconds        = 10
            timeout_seconds       = 3
            failure_threshold     = 12
          }

          liveness_probe {
            tcp_socket {
              port = "s3"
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
        }

        volume {
          name = "data"

          persistent_volume_claim {
            claim_name = kubernetes_persistent_volume_claim_v1.seaweedfs.metadata[0].name
          }
        }
      }
    }
  }

  depends_on = [
    kubernetes_secret_v1.seaweedfs,
  ]
}

resource "kubernetes_service_v1" "seaweedfs" {
  metadata {
    name      = local.name
    namespace = var.namespace
  }

  spec {
    selector = {
      app = local.name
    }

    port {
      name        = "s3"
      port        = 8333
      target_port = "s3"
    }

    port {
      name        = "master"
      port        = 9333
      target_port = "master"
    }

    port {
      name        = "filer"
      port        = 8888
      target_port = "filer"
    }

    port {
      name        = "metrics"
      port        = 9327
      target_port = "metrics"
    }

    type = "ClusterIP"
  }
}

resource "kubernetes_manifest" "seaweedfs_service_monitor" {
  manifest = {
    apiVersion = "monitoring.coreos.com/v1"
    kind       = "ServiceMonitor"

    metadata = {
      name      = local.name
      namespace = var.namespace

      labels = {
        release = "beacons"
      }
    }

    spec = {
      selector = {
        matchLabels = {
          app = local.name
        }
      }

      namespaceSelector = {
        matchNames = [
          var.namespace
        ]
      }

      endpoints = [
        {
          port     = "metrics"
          path     = "/metrics"
          interval = "1m"
        }
      ]
    }
  }

  depends_on = [
    kubernetes_service_v1.seaweedfs
  ]
}