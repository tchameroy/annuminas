resource "helm_release" "kube_prometheus_stack" {
  name       = "kube-prometheus-stack"
  repository = "https://prometheus-community.github.io/helm-charts"
  chart      = "kube-prometheus-stack"
  version    = local.kube_prometheus_stack.chart_version

  namespace        = local.cluster_name
  create_namespace = true

  values = [
    yamlencode({
      grafana = {
        enabled = false
      }

      prometheus = {
        prometheusSpec = {
          retention = local.kube_prometheus_stack.retention

          storageSpec = {
            volumeClaimTemplate = {
              spec = {
                accessModes = ["ReadWriteOnce"]

                resources = {
                  requests = {
                    storage = local.kube_prometheus_stack.storage_size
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