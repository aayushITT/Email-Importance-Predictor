"""
Simple email importance training:
- reads data/train.jsonl and data/test.jsonl
- TF-IDF + LogisticRegression (3 classes: low, normal, important)
- saves artifacts/model.pkl and artifacts/metrics.json
"""

import json
import os
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent
TRAIN_PATH = ROOT / "data" / "train.jsonl"
TEST_PATH = ROOT / "data" / "test.jsonl"


def load_jsonl(path: Path):
    texts, labels = [], []
    with path.open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            text = f"{row['subject']} {row['body_text']}".strip()
            texts.append(text)
            labels.append(int(row["importance"]))
    return texts, labels


def main():
    X_train, y_train = load_jsonl(TRAIN_PATH)
    X_test, y_test = load_jsonl(TEST_PATH)

    model = Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1)),
            ("clf", LogisticRegression(max_iter=300)),
        ]
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)

    os.makedirs(ROOT / "artifacts", exist_ok=True)
    model_path = ROOT / "artifacts" / "model.pkl"
    joblib.dump(model, model_path)

    metrics = {"accuracy": float(acc), "test_size": len(y_test)}
    with open(ROOT / "artifacts" / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print(f"Saved model to {model_path}")
    print(f"Test accuracy: {acc:.4f} ({len(y_test)} examples)")


if __name__ == "__main__":
    main()