variable "namespace" {
  type = string
}

variable "image" {
  type    = string
  default = "ghcr.io/tchameroy/ambient-weather-exporter:v0.1.0"
}

variable "ambient_application_key" {
  type      = string
  sensitive = true
}

variable "ambient_api_key" {
  type      = string
  sensitive = true
}