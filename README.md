# Email importance prediction (MLOps)

Working directory: `C:\MLOPS\EmailImportancePrediction`

## Data

| File | Purpose |
|------|---------|
| `data/processed/email-importance/email_importance_train.jsonl` | Training (2,602 rows) |
| `data/processed/email-importance/email_importance_test.jsonl` | Test / curl smoke (291 rows) |
| `*.jsonl.gz` | Same content, compressed |
| `data/raw/lingspam_public/` | Source corpus (Ling-Spam) |

## Docs

- `docs/email-importance-dataset-and-curl.md` — POST body shape, curl / PowerShell examples
- `docs/mlops-email-importance-project-plan.md` — Full phased MLOps roadmap

## Regenerate datasets

```bash
cd /c/MLOPS/EmailImportancePrediction
python scripts/build_email_importance_dataset.py
```