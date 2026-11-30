variable "frontend_image" {
  type    = string
  default = "douaazaatout/eventmanager-frontend:latest"
}

variable "api_base_url" {
  type = string
}

variable "replicas" {
  type    = number
  default = 2
}