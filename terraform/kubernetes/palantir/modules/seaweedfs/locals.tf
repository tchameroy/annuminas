locals {
  name         = "seaweedfs"
  image        = "chrislusf/seaweedfs:4.40"
  bucket_name  = "annuminas-thanos"
  storage_size = "125Gi"
}