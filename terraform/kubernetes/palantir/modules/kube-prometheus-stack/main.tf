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
        prometheusSpec = {
          retention = local.retention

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
}