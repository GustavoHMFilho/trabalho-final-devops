variable "image" {
  type        = string
  description = "Imagem OCI imutável que será implantada"
  default     = "devops-final:local"
}

variable "app_version" {
  type        = string
  description = "Versão exibida pela API"
  default     = "1.0.0"
}

job "devops-api" {
  datacenters = ["dc1"]
  type        = "service"

  update {
    max_parallel     = 1
    min_healthy_time = "10s"
    healthy_deadline = "2m"
    auto_revert      = true
    canary           = 1
  }

  group "api" {
    count = 2

    network {
      port "http" {
        to = 8000
      }
    }

    service {
      name     = "devops-api"
      port     = "http"
      provider = "nomad"

      check {
        name     = "health"
        type     = "http"
        path     = "/health"
        interval = "10s"
        timeout  = "2s"
      }
    }

    restart {
      attempts = 3
      interval = "5m"
      delay    = "5s"
      mode     = "fail"
    }

    task "api" {
      driver = "docker"

      config {
        image      = var.image
        ports      = ["http"]
        force_pull = false
      }

      env {
        APP_ENV     = "nomad"
        APP_VERSION = var.app_version
      }

      resources {
        cpu    = 500
        memory = 256
      }

      kill_signal  = "SIGTERM"
      kill_timeout = "15s"
    }
  }
}
