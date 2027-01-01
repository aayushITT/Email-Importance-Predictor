#!/usr/bin/env bash
# kind cluster with fixed host ports — no port-forward. Stays up while Docker/kind run.
# Host: 9000 S3 | 5000 MLflow | 5001 API
set -euo pipefail

CLUSTER="${CLUSTER:-mlops-learn}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "== Recreate kind (required once to wire host ports 9000 / 5000 / 5001) =="
kind delete cluster --name "$CLUSTER" 2>/dev/null || true
kind create cluster --name "$CLUSTER" --config k8s/kind/kind-config.yaml
kubectl cluster-info --context "kind-${CLUSTER}"

echo "== S3 (DVC) =="
"$ROOT/scripts/setup-minio-kind.sh"

echo "== S3 buckets =="
if command -v aws >/dev/null 2>&1; then
  export AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test
  aws --endpoint-url http://127.0.0.1:9000 s3 mb s3://dvc-data 2>/dev/null || true
  aws --endpoint-url http://127.0.0.1:9000 s3 mb s3://mlflow-artifacts 2>/dev/null || true
fi

echo "== MLflow =="
"$ROOT/scripts/setup-mlflow-kind.sh"

echo "== Predict API =="
"$ROOT/scripts/setup-api-kind.sh"

echo "== Health (persistent URLs) =="
curl -sf http://127.0.0.1:9000 >/dev/null && echo "S3     http://127.0.0.1:9000  OK" || echo "S3     FAILED"
curl -sf http://127.0.0.1:5000/health >/dev/null && echo "MLflow http://127.0.0.1:5000  OK" || echo "MLflow FAILED"
curl -sf http://127.0.0.1:5001/ready >/dev/null && echo "API    http://127.0.0.1:5001  OK" || echo "API    FAILED"

echo ""
echo "No port-forward. Close terminal anytime; URLs work until: kind delete cluster / Docker stops."