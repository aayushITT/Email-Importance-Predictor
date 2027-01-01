"""
Train email importance classifier; logs to MLflow when MLFLOW_TRACKING_URI is set.
"""

import json
import os
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent
TRAIN_PATH = ROOT / "data" / "train.jsonl"
TEST_PATH = ROOT / "data" / "test.jsonl"
ARTIFACTS = ROOT / "artifacts"


def _configure_s3_for_mlflow() -> None:
    """Optional: only if MLflow server uses S3 artifact root (current kind setup uses file store in pod)."""
    os.environ.setdefault("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")
    os.environ.setdefault("AWS_ACCESS_KEY_ID", "test")
    os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "test")
    os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
    os.environ.setdefault("MLFLOW_S3_ENDPOINT_URL", "http://127.0.0.1:9000")


def load_jsonl(path: Path):
    texts, labels = [], []
    with path.open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            text = f"{row['subject']} {row['body_text']}".strip()
            texts.append(text)
            labels.append(int(row["importance"]))
    return texts, labels


def train_and_save():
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

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    model_path = ARTIFACTS / "model.pkl"
    joblib.dump(model, model_path)

    metrics = {"accuracy": float(acc), "test_size": len(y_test)}
    metrics_path = ARTIFACTS / "metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    return model, acc, metrics, model_path, metrics_path


def main():
    tracking = os.getenv("MLFLOW_TRACKING_URI")
    _configure_s3_for_mlflow()

    if tracking:
        mlflow.set_tracking_uri(tracking)
        mlflow.set_experiment("email-importance")
        with mlflow.start_run(run_name="tfidf-logreg") as run:
            mlflow.log_param("vectorizer", "tfidf")
            mlflow.log_param("classifier", "logistic_regression")
            mlflow.log_param("train_rows", len(load_jsonl(TRAIN_PATH)))

            model, acc, metrics, model_path, metrics_path = train_and_save()
            mlflow.log_metric("accuracy", acc)
            mlflow.log_artifact(str(metrics_path))
            mlflow.sklearn.log_model(model, artifact_path="model", registered_model_name="email-importance")

            print(f"MLflow run id: {run.info.run_id}")
    else:
        model, acc, metrics, model_path, _ = train_and_save()
        print("(Set MLFLOW_TRACKING_URI to log runs)")

    print(f"Saved model to {model_path}")
    print(f"Test accuracy: {acc:.4f}")


if __name__ == "__main__":
    main()