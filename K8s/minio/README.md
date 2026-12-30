# S3 for DVC (kind)

**`minio/minio` and `bitnami/minio` are gone from Docker Hub** (manifest unknown / access denied).

This folder deploys **[Adobe S3 Mock](https://hub.docker.com/r/adobe/s3mock)** — enough for `dvc push` / `dvc pull`.

## Option A — kind (your plan)

```bash
docker pull adobe/s3mock:latest
chmod +x scripts/setup-minio-kind.sh
./scripts/setup-minio-kind.sh
```

## Option B — Docker only (if kind still fails)

```bash
chmod +x scripts/run-s3-docker.sh
./scripts/run-s3-docker.sh
```

## DVC remote

```bash
dvc remote add -d minio s3://dvc-data/email-importance
dvc remote modify minio endpointurl http://127.0.0.1:9000
dvc remote modify --local minio access_key_id test
dvc remote modify --local minio secret_access_key test
dvc push
```

`k8s/minio/secret.yaml` is **not used** by S3 Mock (legacy MinIO manifests). PVC optional — current deployment uses no volume.