# MLflow on kind (same as S3)

| Service | NodePort | Host (kind-config) |
|---------|----------|---------------------|
| S3 Mock | 30900 | **9000** |
| MLflow  | 30500 | **5000** |

No `kubectl port-forward` needed.

**Full bootstrap (recreates cluster, wires ports, deploys S3 + MLflow):**

```bash
chmod +x scripts/bootstrap-kind-mlops.sh
./scripts/bootstrap-kind-mlops.sh
```

**MLflow only** (cluster already has port 5000 mapped):

```bash
./scripts/setup-mlflow-kind.sh
```