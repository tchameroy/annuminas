provider "kubernetes" {
  config_path = pathexpand("~/.kube/clusters/palantir.yaml")
}

provider "helm" {
  kubernetes = {
    config_path = pathexpand("~/.kube/clusters/palantir.yaml")
  }
}