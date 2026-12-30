#!/usr/bin/env bash
# S3-compatible store for DVC (Adobe S3 Mock — image still on Docker Hub).
set -euo pipefail

CLUSTER="${CLUSTER:-mlops-learn}"
IMAGE="${IMAGE:-adobe/s3mock:latest}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "== 1. Pull (must succeed) =="
docker pull "$IMAGE"

echo "== 2. Load into kind ($CLUSTER) — avoids ErrImagePull inside cluster =="
kind load docker-image "$IMAGE" --name "$CLUSTER"

echo "== 3. Deploy =="
kubectl apply -f "$ROOT/k8s/namespaces/namespaces.yaml"
kubectl apply -f "$ROOT/k8s/minio/deployment.yaml"
kubectl apply -f "$ROOT/k8s/minio/service.yaml"

echo "== 4. Wait =="
kubectl -n minio delete pod -l app=minio --ignore-not-found --wait=true 2>/dev/null || true
kubectl -n minio rollout status deployment/minio --timeout=180s
kubectl -n minio get pods

echo "== 5. DVC uses http://127.0.0.1:9000 (mapped to S3 Mock :9090) =="
echo "    dvc remote modify --local minio access_key_id test"
echo "    dvc remote modify --local minio secret_access_key test"
echo "    dvc remote modify minio endpointurl http://127.0.0.1:9000"