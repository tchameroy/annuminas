resource "helm_release" "beacons" {
  name      = "beacons"
  namespace = var.namespace

  repository = "https://grafana.github.io/helm-charts"
  chart      = "grafana"
  version    = local.chart_version

  set = [
    {
      name  = "image.tag"
      value = local.app_version
    },
    {
      name  = "persistence.enabled"
      value = "true"
    },
    {
      name  = "persistence.size"
      value = local.storage_size
    },
    {
      name  = "service.type"
      value = local.service_type
    },
    {
      name  = "service.nodePort"
      value = tostring(local.node_port)
    },
    {
      name  = "initChownData.enabled"
      value = "false"
    },
    {
      name  = "adminPassword"
      value = var.admin_password
    }
  ]
}