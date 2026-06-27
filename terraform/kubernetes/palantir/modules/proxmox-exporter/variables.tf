variable "namespace" {
  type = string
}

variable "proxmox_host" {
  type = string
}

variable "token_value" {
  type      = string
  sensitive = true
}