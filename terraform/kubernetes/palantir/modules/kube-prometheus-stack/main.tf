resource "kubernetes_secret_v1" "thanos_object_store" {
  metadata {
    name      = "thanos-object-store"
    namespace = var.namespace
  }

  data = {
    "objstore.yaml" = yamlencode({
      type = "S3"

      config = {
        bucket     = "annuminas-thanos"
        endpoint   = "seaweedfs.${var.namespace}.svc.cluster.local:8333"
        access_key = var.thanos_object_store_access_key
        secret_key = var.thanos_object_store_secret_key
        insecure   = true
      }
    })
  }

  type = "Opaque"
}

resource "helm_release" "kube_prometheus_stack" {
  name       = "kube-prometheus-stack"
  repository = "https://prometheus-community.github.io/helm-charts"
  chart      = "kube-prometheus-stack"
  version    = local.chart_version

  namespace        = var.namespace
  create_namespace = true

  values = [
    yamlencode({
      grafana = {
        enabled = false
      }

      prometheus = {
        # Create a headless Service that exposes the Thanos sidecar.
        thanosService = {
          enabled = true

          portName       = "grpc"
          port           = 10901
          targetPort     = "grpc"
          httpPortName   = "http"
          httpPort       = 10902
          targetHttpPort = "http"
        }

        # Automatically scrape the sidecar's /metrics endpoint.
        thanosServiceMonitor = {
          enabled  = true
          interval = "30s"

          additionalLabels = {
            release = "kube-prometheus-stack"
          }
        }

        prometheusSpec = {
          retention = local.retention

          externalLabels = {
            cluster = "palantir"
          }

          thanos = {
            objectStorageConfig = {
              existingSecret = {
                name = kubernetes_secret_v1.thanos_object_store.metadata[0].name
                key  = "objstore.yaml"
              }
            }
          }

          storageSpec = {
            volumeClaimTemplate = {
              spec = {
                accessModes = ["ReadWriteOnce"]

                resources = {
                  requests = {
                    storage = local.storage_size
                  }
                }
              }
            }
          }
        }
      }
    })
  ]

  depends_on = [
    kubernetes_secret_v1.thanos_object_store
  ]
}