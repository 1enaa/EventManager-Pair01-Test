variable "docker_username" {
  description = "Docker Hub username"
  type        = string
  default     = "douaazaatout"
}

variable "api_base_url" {
  description = "Backend API URL provided by Student A"
  type        = string
  default     = "http://100.111.223.65:8000"
}

variable "postgres_password" {
  type      = string
  sensitive = true
}
