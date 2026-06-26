resource "kubernetes_namespace" "palantir" {
  metadata {
    name = local.cluster_name
  }
}