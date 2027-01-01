# Phase 4 — API on kind

Deploy Flask **`app.py`** in namespace **`email-ml`**.

## Ports (same pattern as S3 / MLflow)

| Service | NodePort | Host |
|---------|----------|------|
| S3 | 30900 | 9000 |
| MLflow | 30500 | 5000 |
| **API** | **30501** | **5001** |

`k8s/kind/kind-config.yaml` maps **nodePort 30501 → host 5001** (same idea as S3/MLflow). **No port-forward.**

If `:5001` does not work, the cluster was created before that mapping — **recreate once**:

```bash
chmod +x scripts/bootstrap-kind-mlops.sh
./scripts/bootstrap-kind-mlops.sh
```

API only (cluster already has port maps):

```bash
./scripts/setup-api-kind.sh
```

Builds image with **`artifacts/model.pkl`** baked in (runs `python train.py` if missing).

## curl

```bash
curl -sS http://127.0.0.1:5001/health
curl -sS http://127.0.0.1:5001/ready

curl -sS -X POST http://127.0.0.1:5001/predict \
  -H "Content-Type: application/json" \
  -d '{"subject":"URGENT action required","body_text":"Verify your account within 24 hours."}'
```

## Local Docker (optional)

```bash
docker build -f Dockerfile.api -t local/email-importance-api:latest .
docker run --rm -p 5001:5001 local/email-importance-api:latest
```

## Later

- Load model from MLflow: `models:/email-importance/Production`
- HPA, 2 replicas, ingress (Traefik)