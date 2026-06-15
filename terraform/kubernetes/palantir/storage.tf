resource "helm_release" "local_path_provisioner" {
  name      = "local-path-provisioner"
  namespace = "local-path-storage"

  repository = "https://charts.containeroo.ch"
  chart      = "local-path-provisioner"

  create_namespace = true

  set = [
    {
      name  = "storageClass.defaultClass"
      value = "true"
    }
  ]
}