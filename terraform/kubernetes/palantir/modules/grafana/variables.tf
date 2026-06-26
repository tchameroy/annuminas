variable "namespace" {
  type = string
}

variable "admin_password" {
  type      = string
  sensitive = true
}