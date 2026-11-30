
output "frontend_service_name" {
  value = kubernetes_service.frontend.metadata[0].name
}

output "frontend_service_type" {
  value = kubernetes_service.frontend.spec[0].type
}
