#!/usr/bin/env bash
# Run in WSL. Prints which MinIO-related images your Docker can pull.
set -u
IMAGES=(
  "adobe/s3mock:latest"
  "scality/s3server:latest"
)
for img in "${IMAGES[@]}"; do
  echo "======== $img ========"
  if docker pull "$img"; then
    echo "OK: $img"
  else
    echo "FAIL: $img"
  fi
done