variable "namespace" {
  type = string
}

variable "image" {
  type    = string
  default = "ghcr.io/tchameroy/ambient-weather-exporter:v0.1.1"
}

variable "ambient_application_key" {
  type      = string
  sensitive = true
}

variable "ambient_api_key" {
  type      = string
  sensitive = true
}

variable "sensor_outdoor_name" {
  type    = string
  default = "outdoor"
}

variable "sensor_in_name" {
  type    = string
  default = "indoor"
}

variable "sensor_1_name" {
  type    = string
  default = "1"
}

variable "sensor_2_name" {
  type    = string
  default = "2"
}

variable "sensor_3_name" {
  type    = string
  default = "3"
}

variable "sensor_4_name" {
  type    = string
  default = "4"
}

variable "sensor_5_name" {
  type    = string
  default = "5"
}

variable "sensor_6_name" {
  type    = string
  default = "6"
}

variable "sensor_7_name" {
  type    = string
  default = "7"
}

variable "sensor_8_name" {
  type    = string
  default = "8"
}