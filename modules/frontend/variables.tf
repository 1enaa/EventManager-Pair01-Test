variable "frontend_image" {
  type    = string
  default = "linasahour/eventmanager-frontend:latest"
}

variable "api_base_url" {
  type = string
}

variable "replicas" {
  type    = number
  default = 2
}