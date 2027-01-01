#!/usr/bin/env bash
set -uo pipefail
echo "=== pods ==="
kubectl -n mlflow get pods
echo "=== mlflow logs (current) ==="
kubectl -n mlflow logs deployment/mlflow --tail=80 2>/dev/null || true
echo "=== mlflow logs (previous crash) ==="
kubectl -n mlflow logs deployment/mlflow --previous --tail=80 2>/dev/null || true
echo "=== describe ==="
kubectl -n mlflow describe pod -l app=mlflow | tail -30