variable "namespace" {
  description = "Kubernetes namespace in which Thanos will be deployed."
  type        = string
}

variable "objstore_secret_name" {
  description = "Name of the Kubernetes Secret containing objstore.yaml."
  type        = string
}