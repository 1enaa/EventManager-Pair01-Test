variable "namespace" {
  type    = string
  default = "default"
}

variable "db_user" {
  type    = string
  default = "postgres"
}

variable "db_password" {
  type      = string
  sensitive = true
}

variable "db_name" {
  type    = string
  default = "eventsdb"
}

variable "storage_size" {
  type    = string
  default = "1Gi"
}
