#!/usr/bin/env bash
# MLflow on Docker host (bypass kind). Use port 5002 if kind owns 5000.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IMAGE="${IMAGE:-local/mlflow:2.19.0}"
PORT="${PORT:-5002}"

docker build -f "$ROOT/docker/Dockerfile.mlflow" -t "$IMAGE" "$ROOT/docker"
docker rm -f mlflow-dev 2>/dev/null || true
docker run -d --name mlflow-dev -p "${PORT}:5000" \
  -v mlflow-dev-data:/data \
  "$IMAGE" \
  server --host 0.0.0.0 --port 5000 \
  --backend-store-uri sqlite:////data/mlflow.db \
  --default-artifact-root file:///data/artifacts

sleep 5
curl -sf "http://127.0.0.1:${PORT}/health" && echo ""
echo "MLflow: http://127.0.0.1:${PORT}"
echo "export MLFLOW_TRACKING_URI=http://127.0.0.1:${PORT}"