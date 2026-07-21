locals {
  image = "quay.io/thanos/thanos:v0.41.0"

  query_name         = "thanos-query"
  store_gateway_name = "thanos-store-gateway"
  compactor_name     = "thanos-compactor"

  grpc_port = 10901
  http_port = 10902

  objstore_mount_path = "/etc/thanos"
  objstore_file       = "objstore.yaml"

  store_gateway_storage_size = "5Gi"
  compactor_storage_size     = "20Gi"

  metrics_interval = "1m"

  common_labels = {
    app = "thanos"
  }
}