output "thanos_objstore_secret_name" {
  description = "Name of the Kubernetes Secret containing the Thanos object-store configuration."
  value       = kubernetes_secret_v1.thanos_object_store.metadata[0].name
}