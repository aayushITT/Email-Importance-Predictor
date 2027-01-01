#!/usr/bin/env bash
set -euo pipefail
CLUSTER="${CLUSTER:-mlops-learn}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IMAGE="${IMAGE:-local/email-importance-api:latest}"

cd "$ROOT"

if [[ ! -f artifacts/model.pkl ]]; then
  echo "No artifacts/model.pkl — training locally first..."
  python train.py
fi

echo "== Build API image =="
docker build -f Dockerfile.api -t "$IMAGE" .

echo "== kind load =="
kind load docker-image "$IMAGE" --name "$CLUSTER"

echo "== Deploy =="
kubectl apply -f "$ROOT/k8s/namespaces/namespaces.yaml"
kubectl apply -f "$ROOT/k8s/email-ml/deployment.yaml"
kubectl apply -f "$ROOT/k8s/email-ml/service.yaml"

kubectl -n email-ml rollout status deployment/email-importance-api --timeout=120s
kubectl -n email-ml get pods,svc

echo ""
echo "API: http://127.0.0.1:5001 (needs kind created with k8s/kind/kind-config.yaml port 30501→5001)"
if curl -sf http://127.0.0.1:5001/ready >/dev/null; then
  echo "Ready: OK"
  curl -sS -X POST http://127.0.0.1:5001/predict \
    -H "Content-Type: application/json" \
    -d '{"subject":"Team sync","body_text":"Agenda for Monday"}'
  echo ""
else
  echo "Host :5001 not reachable. Recreate cluster once:"
  echo "  ./scripts/bootstrap-kind-mlops.sh"
  exit 1
fi