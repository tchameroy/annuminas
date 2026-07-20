output "s3_endpoint" {
  description = "Internal SeaweedFS S3 endpoint."
  value       = "http://${kubernetes_service_v1.seaweedfs.metadata[0].name}.${var.namespace}.svc.cluster.local:8333"
}

output "service_name" {
  description = "SeaweedFS Kubernetes service name."
  value       = kubernetes_service_v1.seaweedfs.metadata[0].name
}

output "bucket_name" {
  description = "S3 bucket used for Thanos blocks."
  value       = local.bucket_name
}