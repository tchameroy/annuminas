variable "namespace" {
  type = string
}

variable "image" {
  type    = string
  default = "ghcr.io/tchameroy/annuminas/omlet-exporter:v0.1.4"
}

variable "omlet_api_key" {
  type      = string
  sensitive = true
}

variable "poll_interval_seconds" {
  type    = string
  default = "60"
}