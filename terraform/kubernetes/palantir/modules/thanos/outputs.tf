output "query_service_name" {
  description = "Kubernetes Service name for Thanos Query."
  value       = kubernetes_service_v1.query.metadata[0].name
}

output "query_url" {
  description = "Internal Prometheus-compatible URL for Thanos Query."
  value       = "http://${kubernetes_service_v1.query.metadata[0].name}.${var.namespace}.svc.cluster.local:${local.http_port}"
}