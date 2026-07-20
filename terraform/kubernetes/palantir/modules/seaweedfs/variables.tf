variable "namespace" {
  description = "Kubernetes namespace where SeaweedFS will be deployed."
  type        = string
}

variable "access_key" {
  description = "S3 access key used by Thanos."
  type        = string
  sensitive   = true
}

variable "secret_key" {
  description = "S3 secret key used by Thanos."
  type        = string
  sensitive   = true
}