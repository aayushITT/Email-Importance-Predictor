# Simple curl tests

Restart after retrain: `python train.py` then `python app.py`

## Health

```bash
curl -sS http://127.0.0.1:5001/health
```

## Predict (3 examples)

Low (spam):

```bash
curl -sS -X POST http://127.0.0.1:5001/predict \
  -H "Content-Type: application/json" \
  -d "{\"subject\":\"Free lottery winner click now\",\"body_text\":\"You won millions send money wire transfer.\"}"
```

Important:

```bash
curl -sS -X POST http://127.0.0.1:5001/predict \
  -H "Content-Type: application/json" \
  -d "{\"subject\":\"URGENT action required\",\"body_text\":\"Verify your account within 24 hours.\"}"
```

Normal:

```bash
curl -sS -X POST http://127.0.0.1:5001/predict \
  -H "Content-Type: application/json" \
  -d "{\"subject\":\"Team sync\",\"body_text\":\"Agenda for Monday: roadmap and hiring.\"}"
```

POST body: only `subject` and `body_text` are required.

## On kind (after `./scripts/setup-api-kind.sh`)

```bash
curl -sS http://127.0.0.1:5001/health
curl -sS -X POST http://127.0.0.1:5001/predict \
  -H "Content-Type: application/json" \
  -d @data/processed/email-importance/samples/classify_request_example.json
```

(Or use the JSON examples above; host **5001** = API, **5000** = MLflow UI.)