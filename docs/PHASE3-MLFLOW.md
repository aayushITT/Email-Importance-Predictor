# Phase 3 — MLflow on kind (like S3 on :9000)

MLflow UI is on **http://127.0.0.1:5000** via **NodePort 30500** + kind `extraPortMappings` — no open terminal, same as S3 on **:9000**.

## One-time bootstrap (recommended)

WSL, Docker running:

```bash
cd "/mnt/c/New folder/MLOPS/Email-Importance-Predictor"
chmod +x scripts/bootstrap-kind-mlops.sh
./scripts/bootstrap-kind-mlops.sh
```

Creates `mlops-learn`, deploys S3 + Postgres + MLflow, checks health.

## Verify (anytime)

```bash
curl -sS http://127.0.0.1:9000 | head -c 80
curl -sS http://127.0.0.1:5000/health
```

Browser: **http://127.0.0.1:5000**

MLflow **run artifacts** are stored on a pod volume (`file:///data/artifacts`) so the server starts reliably. **DVC** still uses S3 on `:9000`.

## Train and log a run

```bash
source .venv/Scripts/activate
pip install -r requirements.txt

export MLFLOW_TRACKING_URI=http://127.0.0.1:5000
export MLFLOW_S3_ENDPOINT_URL=http://127.0.0.1:9000
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test

python train.py
```

Experiment: **`email-importance`** · Registry model: **`email-importance`**

## Already have kind without :5000?

Only if `curl http://127.0.0.1:5000/health` fails — run **`bootstrap-kind-mlops.sh`** once (recreates cluster; redeploys stacks).

## Troubleshooting

| Issue | Fix |
|--------|-----|
| `ImagePullBackOff` | Build `local/mlflow:2.19.0` via `setup-mlflow-kind.sh` (`mlflow/mlflow` removed from Docker Hub) |
| `:5000` connection refused | Cluster missing port map → `bootstrap-kind-mlops.sh` |
| Artifact upload fails | Bucket `mlflow-artifacts` + env vars on client |
| Pod `Error` / CrashLoop | Rebuild image (`setup-mlflow-kind.sh`), then `kubectl -n mlflow logs deployment/mlflow --previous` |