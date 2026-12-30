from flask import Flask, request, jsonify
import joblib
from pathlib import Path

app = Flask(__name__)
ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "artifacts" / "model.pkl"

LABELS = {0: "low", 1: "normal", 2: "important"}

if not MODEL_PATH.exists():
    import train as _train

    _train.main()

model = joblib.load(MODEL_PATH)


def to_text(data: dict) -> str:
    subject = (data.get("subject") or "").strip()
    body = (data.get("body_text") or data.get("body") or "").strip()
    return f"{subject} {body}".strip()


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/predict", methods=["POST"])
def predict():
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
    app.run(host="0.0.0.0", port=5001)