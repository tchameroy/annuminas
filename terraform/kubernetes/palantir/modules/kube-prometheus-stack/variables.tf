variable "namespace" {
  type = string
}

variable "thanos_object_store_access_key" {
  description = "Access key used by Thanos to connect to the S3-compatible object store."
  type        = string
  sensitive   = true
}

variable "thanos_object_store_secret_key" {
  description = "Secret key used by Thanos to connect to the S3-compatible object store."
  type        = string
  sensitive   = true
}