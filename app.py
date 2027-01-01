import os
from pathlib import Path

import joblib
from flask import Flask, jsonify, request

app = Flask(__name__)
ROOT = Path(__file__).resolve().parent
MODEL_PATH = Path(os.getenv("MODEL_PATH", ROOT / "artifacts" / "model.pkl"))
PORT = int(os.getenv("PORT", "5001"))

LABELS = {0: "low", 1: "normal", 2: "important"}

model = None


def load_model() -> None:
    global model
    if model is not None:
        return
    if not MODEL_PATH.is_file():
        if os.getenv("ALLOW_TRAIN_ON_STARTUP", "").lower() in ("1", "true", "yes"):
            import train as _train

            _train.main()
        else:
            raise FileNotFoundError(f"Model not found: {MODEL_PATH}")
    model = joblib.load(MODEL_PATH)


def to_text(data: dict) -> str:
    subject = (data.get("subject") or "").strip()
    body = (data.get("body_text") or data.get("body") or "").strip()
    return f"{subject} {body}".strip()


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/ready", methods=["GET"])
def ready():
    try:
        load_model()
        return jsonify({"status": "ready", "model": str(MODEL_PATH)})
    except Exception as exc:
        return jsonify({"status": "not_ready", "error": str(exc)}), 503


@app.route("/predict", methods=["POST"])
def predict():
    load_model()
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "JSON body required"}), 400
    text = to_text(data)
    if not text:
        return jsonify({"error": "need subject and/or body_text"}), 400

    importance = int(model.predict([text])[0])
    return jsonify(
        {
            "importance": importance,
            "importance_label": LABELS.get(importance, str(importance)),
            "is_important": importance == 2,
        }
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)