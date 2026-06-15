resource "helm_release" "beacons" {
  name      = "beacons"
  namespace = kubernetes_namespace.palantir.metadata[0].name

  repository = "https://grafana.github.io/helm-charts"
  chart      = "grafana"
  version    = local.grafana.chart_version

  depends_on = [
    kubernetes_namespace.palantir
  ]

  set = [
    {
      name  = "image.tag"
      value = local.grafana.app_version
    },
    {
      name  = "persistence.enabled"
      value = "true"
    },
    {
      name  = "persistence.size"
      value = local.grafana.storage_size
    },
    {
      name  = "service.type"
      value = local.grafana.service_type
    },
    {
      name  = "service.nodePort"
      value = tostring(local.grafana.node_port)
    },
    {
      name  = "initChownData.enabled"
      value = "false"
    }
  ]
}