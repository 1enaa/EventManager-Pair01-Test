terraform {
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.20"
    }
  }
}

provider "kubernetes" {
  config_path    = "~/.kube/config"
  config_context = "docker-desktop"
}

module "postgres" {
  source      = "./modules/postgres"
  db_password = var.postgres_password
}

module "backend" {
  source               = "./modules/backend"
  postgres_host        = module.postgres.service_name
  postgres_secret_name = module.postgres.secret_name

  depends_on = [module.postgres]
}

module "frontend" {
  source         = "./modules/frontend"
  frontend_image = "${var.docker_username}/eventmanager-frontend:latest"
  api_base_url   = var.api_base_url
  replicas       = 2
}
