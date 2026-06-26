module "grafana" {
  source = "./modules/grafana"

  namespace = kubernetes_namespace.palantir.metadata[0].name
  admin_password = data.sops_file.grafana.data["admin_password"]
}

module "kube_prometheus_stack" {
  source = "./modules/kube-prometheus-stack"

  namespace = kubernetes_namespace.palantir.metadata[0].name
}