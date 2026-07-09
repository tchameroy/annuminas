variable "namespace" {
  type = string
}

variable "image" {
  type    = string
  default = "ghcr.io/tchameroy/weather-adapter:v0.1.2"
}

variable "nws_forecast_url" {
  type      = string
  sensitive = true
}

variable "cache_ttl_minutes" {
  type    = string
  default = "15"
}