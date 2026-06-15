resource "kubernetes_namespace" "palantir" {
  metadata {
    name = "palantir"
  }
}