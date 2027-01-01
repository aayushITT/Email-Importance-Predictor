#!/usr/bin/env bash
set -euo pipefail
CLUSTER="${CLUSTER:-mlops-learn}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MLFLOW_IMAGE="${MLFLOW_IMAGE:-local/mlflow:2.19.0}"

echo "== Test image on Docker host (port 5002) =="
docker pull python:3.11-slim
docker build -f "$ROOT/docker/Dockerfile.mlflow" -t "$MLFLOW_IMAGE" "$ROOT/docker"
docker rm -f mlflow-smoke-test 2>/dev/null || true
docker run -d --name mlflow-smoke-test -p 5002:5000 \
  -v mlflow-smoke-data:/data \
  "$MLFLOW_IMAGE" \
  server --host 0.0.0.0 --port 5000 \
  --backend-store-uri sqlite:////data/mlflow.db \
  --default-artifact-root file:///data/artifacts
sleep 8
if curl -sf http://127.0.0.1:5002/health >/dev/null; then
  echo "Smoke test OK on http://127.0.0.1:5002/health"
else
  echo "Smoke test FAILED — container logs:"
  docker logs mlflow-smoke-test --tail 40
  exit 1
fi
docker rm -f mlflow-smoke-test >/dev/null

echo "== kind load =="
kind load docker-image "$MLFLOW_IMAGE" --name "$CLUSTER"

echo "== Deploy MLflow only (sqlite; postgres manifests optional) =="
kubectl apply -f "$ROOT/k8s/namespaces/namespaces.yaml"
kubectl apply -f "$ROOT/k8s/mlflow/mlflow-server.yaml"
kubectl -n mlflow delete pod -l app=mlflow --ignore-not-found --wait=false
kubectl -n mlflow rollout status deployment/mlflow --timeout=300s

kubectl -n mlflow get pods,svc
if curl -sf http://127.0.0.1:5000/health >/dev/null; then
  echo "MLflow on kind: http://127.0.0.1:5000 OK"
else
  echo "Kind :5000 not ready — logs:"
  kubectl -n mlflow logs deployment/mlflow --tail=60
  echo "Use smoke port while debugging: export MLFLOW_TRACKING_URI=http://127.0.0.1:5002"
  exit 1
fi