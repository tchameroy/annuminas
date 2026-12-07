variable "namespace" {
  type = string
}

variable "image" {
  type    = string
  default = "ghcr.io/tchameroy/unifi-protect-snapshot:v0.1.5"
}

variable "unifi_host" {
  type = string
}

variable "unifi_username" {
  type      = string
  sensitive = true
}

variable "unifi_password" {
  type      = string
  sensitive = true
}

variable "refresh_seconds" {
  type    = string
  default = "10"
}

variable "storage_size" {
  type    = string
  default = "2Gi"
}

variable "camera_config_file" {
  type = string
}