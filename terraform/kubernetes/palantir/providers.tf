provider "kubernetes" {
  config_path    = pathexpand("~/.kube/clusters/palantir.yaml")
  config_context = "palantir"
}

provider "helm" {
  kubernetes = {
    config_path    = pathexpand("~/.kube/clusters/palantir.yaml")
    config_context = "palantir"
  }
}