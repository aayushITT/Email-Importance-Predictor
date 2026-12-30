#!/usr/bin/env bash
set -euo pipefail
CLUSTER="${CLUSTER:-mlops-learn}"
IMAGE="${IMAGE:-public.ecr.aws/bitnami/minio:2024.12.18-debian-12-r0}"
docker pull "$IMAGE"
kind load docker-image "$IMAGE" --name "$CLUSTER"
echo "Loaded $IMAGE into kind cluster $CLUSTER"