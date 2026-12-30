# Email importance dataset (train / test) + curl / POST

**Project root:** `C:\MLOPS\EmailImportancePrediction` (run curl/python paths from here).

Built from **Ling-Spam** (`bare/`): spam → `importance: 0` (low), ham → `normal` / rule-based `high` / `urgent`.

**Regenerate:**

```bash
cd C:\MLOPS\EmailImportancePrediction
python scripts/build_email_importance_dataset.py
```

## Two downloads (paths on disk)

| File | Rows | Use |
|------|------|-----|
| `data/processed/email-importance/email_importance_train.jsonl` | 2,602 | Training (`importance` included) |
| `data/processed/email-importance/email_importance_test.jsonl` | 291 | Holdout eval + API smoke tests |

Compressed (same content):

- `data/processed/email-importance/email_importance_train.jsonl.gz`
- `data/processed/email-importance/email_importance_test.jsonl.gz`

Split: **part1–part9 = train**, **part10 = test** (standard Ling-Spam 10-fold holdout).

## Record shape

**Training line** (all fields):

```json
{
  "id": "lingspam-bare-part1-3-1msg1",
  "from": "mmorse@vm1.yorku.ca",
  "subject": "re : 2 . 882 s - > np np",
  "body_text": "...",
  "has_attachment": false,
  "received_at": "1999-03-12T14:00:00Z",
  "importance": 1,
  "importance_label": "normal",
  "is_serious": false,
  "source": "lingspam_bare",
  "split": "train",
  "is_spam_corpus": false
}
```

**POST body** (what your classifier / future email integration should send — no labels):

```json
{
  "from": "mmorse@vm1.yorku.ca",
  "subject": "re : 2 . 882 s - > np np",
  "body_text": "...",
  "has_attachment": false,
  "received_at": "1999-03-12T14:00:00Z"
}
```

Optional future fields: `message_id`, `thread_id`, `snippet` (if you only sync preview text from Gmail/Graph).

## API contract (Phase 1 target)

```http
POST /v1/classify
Content-Type: application/json
X-Model-Version: optional
```

**Request:** JSON object with `from`, `subject`, `body_text`; `has_attachment` and `received_at` optional.

**Response (example):**

```json
{
  "importance": 1,
  "importance_label": "normal",
  "is_serious": false,
  "model_version": "0.1.0"
}
```

## curl examples (local API on port 8000)

Health:

```bash
curl -sS http://127.0.0.1:8000/health
```

Single message (hand-written):

```bash
curl -sS -X POST http://127.0.0.1:8000/v1/classify \
  -H "Content-Type: application/json" \
  -d '{
    "from": "alerts@bank.example",
    "subject": "URGENT: action required on your account",
    "body_text": "Your account will be suspended unless you verify within 24 hours.",
    "has_attachment": false,
    "received_at": "2026-12-30T09:00:00Z"
  }'
```

One line from the **test** set (strip label fields with Python):

```bash
python -c "
import json, sys
row = json.loads(open('data/processed/email-importance/email_importance_test.jsonl', encoding='utf-8').readline())
payload = {k: row[k] for k in ('from','subject','body_text','has_attachment','received_at')}
print(json.dumps(payload))
" | curl -sS -X POST http://127.0.0.1:8000/v1/classify \
  -H "Content-Type: application/json" \
  -d @-
```

**PowerShell** (first test row):

```powershell
$line = Get-Content "data\processed\email-importance\email_importance_test.jsonl" -TotalCount 1 | ConvertFrom-Json
$body = @{
  from = $line.from
  subject = $line.subject
  body_text = $line.body_text
  has_attachment = $line.has_attachment
  received_at = $line.received_at
} | ConvertTo-Json -Compress
Invoke-RestMethod -Uri "http://127.0.0.1:8000/v1/classify" -Method Post -ContentType "application/json" -Body $body
```

## Email service integration (later)

Whether you use **Gmail API**, **Microsoft Graph**, or a **webhook** (SES/SendGrid inbound):

1. Map provider fields → same POST JSON (`from`, `subject`, `body_text`, optional metadata).
2. Keep **raw MIME** in object storage; send **truncated** `body_text` to the classifier (see `BODY_MAX_CHARS` in the build script).
3. Do not log full bodies in production without retention policy; these JSONL files are **public research text**, not your users’ mail.

Webhook sketch (your service receives provider POST, forwards to classifier):

```bash
# Provider → your ingress (example)
curl -sS -X POST https://email-hook.example/v1/inbound \
  -H "Content-Type: application/json" \
  -d @data/processed/email-importance/samples/inbound_webhook_example.json
```

`inbound_webhook_example.json` is a wrapper; your handler extracts `from` / `subject` / `body` and calls `POST /v1/classify` internally.

## Importance scale

| `importance` | `importance_label` | How set in this dataset |
|--------------|--------------------|-------------------------|
| 0 | low | Ling-Spam spam files (`spmsg*.txt`) |
| 1 | normal | Legitimate messages (default) |
| 2 | high | Ham + keyword rules (deadline, legal, …) |
| 3 | urgent | Ham + urgent / action-required rules |

`is_serious` is `true` when `importance >= 2`.