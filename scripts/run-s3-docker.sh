#!/usr/bin/env bash
# Fastest path if kind keeps failing: S3 on Docker host only (still fine for DVC).
set -euo pipefail
IMAGE="${IMAGE:-adobe/s3mock:latest}"
docker rm -f dvc-s3 2>/dev/null || true
docker pull "$IMAGE"
# Default 9002 — kind often already binds host :9000 via kind-config extraPortMappings
HOST_PORT="${HOST_PORT:-9002}"
docker run -d --name dvc-s3 -p "${HOST_PORT}:9090" \
  -e initialBuckets=dvc-data,mlflow-artifacts \
  "$IMAGE"
echo "S3 API: http://127.0.0.1:${HOST_PORT}  buckets: dvc-data, mlflow-artifacts"
echo "DVC: dvc remote modify minio endpointurl http://127.0.0.1:${HOST_PORT}"
echo "DVC creds (dummy): AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test"