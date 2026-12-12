"""Reproducible offline training; vectorizer fits training text only."""
import csv
import hashlib
import json
import pickle
import sys
from pathlib import Path

import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.text_features import prepare_order_text


def train():
    path = ROOT / "data" / "orders.csv"
    with path.open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    training = [r for r in rows if r["split"] == "train"]
    testing = [r for r in rows if r["split"] == "test"]
    assert not ({r["product_description"] for r in training} & {r["product_description"] for r in testing})
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(preprocessor=prepare_order_text, ngram_range=(1, 2), sublinear_tf=True)),
        ("classifier", LogisticRegression(C=4.0, class_weight="balanced", max_iter=1000, random_state=42)),
    ])
    pipeline.fit([r["product_description"] for r in training], [r["priority"] for r in training])
    actual = [r["priority"] for r in testing]
    predicted = pipeline.predict([r["product_description"] for r in testing])
    labels = ["High", "Medium", "Low"]
    metrics = {
        "dataset_source": "Original synthetic Vietnamese examples; educational demonstration only",
        "dataset_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "train_size": len(training), "test_size": len(testing), "random_state": 42,
        "sklearn_version": sklearn.__version__, "labels": labels,
        "accuracy": accuracy_score(actual, predicted),
        "classification_report": classification_report(actual, predicted, labels=labels, output_dict=True, zero_division=0),
        "confusion_matrix": confusion_matrix(actual, predicted, labels=labels).tolist(),
        "label_policy": "Requested delivery <=24h: High; 2-7 days: Medium; >7 days: Low. Explicit urgent handling, deferral and negation also inform labels.",
        "limitations": "Synthetic template-expanded training and authored holdout share domain vocabulary. Not evidence of real-world accuracy; no probability calibration. Relative durations only; no calendar-date resolution.",
    }
    folder = ROOT / "artifacts"
    folder.mkdir(exist_ok=True)
    with (folder / "priority_model.pkl").open("wb") as stream:
        pickle.dump(pipeline, stream, protocol=pickle.HIGHEST_PROTOCOL)
    (folder / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: metrics[k] for k in ["train_size", "test_size", "accuracy", "confusion_matrix"]}))


if __name__ == "__main__":
    train()
