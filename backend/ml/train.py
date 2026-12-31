"""Train and evaluate Multinomial Naive Bayes vs Support Vector Machine (SVM).

No Logistic Regression is used. Uses a stratified train/test split with
deduplication to prevent data leakage, computes real evaluation metrics
(accuracy, precision, recall, F1, confusion matrix), and persists the best
model + TF-IDF vectorizer with joblib.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC

ML_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ML_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from ml.generate_dataset import OUTPUT_CSV, generate_dataset
from ml.preprocessing import clean_text

ARTIFACTS_DIR = ML_DIR / "artifacts"


def _evaluate_model(name: str, model, X_train, y_train, X_test, y_test, labels):
    model.fit(X_train, y_train)
    preds = model.predict(X_test)

    acc = accuracy_score(y_test, preds)
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, preds, average="macro", zero_division=0
    )
    weighted_p, weighted_r, weighted_f1, _ = precision_recall_fscore_support(
        y_test, preds, average="weighted", zero_division=0
    )
    cm = confusion_matrix(y_test, preds, labels=labels).tolist()
    report_dict = classification_report(
        y_test, preds, labels=labels, output_dict=True, zero_division=0
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(model, X_train, y_train, cv=cv, scoring="f1_macro")

    per_class = []
    for lbl in labels:
        stats = report_dict.get(lbl, {})
        per_class.append(
            {
                "category": lbl,
                "precision": round(float(stats.get("precision", 0.0)), 4),
                "recall": round(float(stats.get("recall", 0.0)), 4),
                "f1_score": round(float(stats.get("f1-score", 0.0)), 4),
                "support": int(stats.get("support", 0)),
            }
        )

    return {
        "name": name,
        "accuracy": round(float(acc), 4),
        "macro_precision": round(float(precision), 4),
        "macro_recall": round(float(recall), 4),
        "macro_f1": round(float(f1), 4),
        "weighted_precision": round(float(weighted_p), 4),
        "weighted_recall": round(float(weighted_r), 4),
        "weighted_f1": round(float(weighted_f1), 4),
        "cv_macro_f1_mean": round(float(cv_scores.mean()), 4),
        "cv_macro_f1_std": round(float(cv_scores.std()), 4),
        "confusion_matrix": cm,
        "per_class": per_class,
        "estimator": model,
    }


def train_pipeline() -> dict:
    if not OUTPUT_CSV.exists():
        generate_dataset()

    df = pd.read_csv(OUTPUT_CSV)
    # Combine title + description and clean text
    df["raw_text"] = df["title"].fillna("") + " " + df["description"].fillna("")
    df["cleaned_text"] = df["raw_text"].apply(clean_text)

    # Deduplicate after cleaning to guarantee zero train/test leakage
    df = df.drop_duplicates(subset=["cleaned_text"]).reset_index(drop=True)
    df = df[df["cleaned_text"].str.len() > 3].reset_index(drop=True)

    labels = sorted(df["category"].unique().tolist())
    X_text = df["cleaned_text"].tolist()
    y = df["category"].tolist()

    X_train_text, X_test_text, y_train, y_test = train_test_split(
        X_text,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y,
    )

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=6000,
        sublinear_tf=True,
        min_df=2,
    )
    X_train = vectorizer.fit_transform(X_train_text)
    X_test = vectorizer.transform(X_test_text)

    # 1. Multinomial Naive Bayes
    nb_model = MultinomialNB(alpha=0.3)
    nb_result = _evaluate_model(
        "Multinomial Naive Bayes", nb_model, X_train, y_train, X_test, y_test, labels
    )

    # 2. Support Vector Machine (Calibrated LinearSVC for probability confidence estimates)
    svm_base = LinearSVC(C=1.0, class_weight="balanced", random_state=42, max_iter=3000)
    svm_model = CalibratedClassifierCV(svm_base, cv=5, method="sigmoid")
    svm_result = _evaluate_model(
        "Support Vector Machine (Calibrated LinearSVC)",
        svm_model,
        X_train,
        y_train,
        X_test,
        y_test,
        labels,
    )

    # Select winner by macro F1 on hold-out test set
    candidates = [nb_result, svm_result]
    best = max(candidates, key=lambda r: (r["macro_f1"], r["accuracy"]))

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best["estimator"], ARTIFACTS_DIR / "model.joblib")
    joblib.dump(vectorizer, ARTIFACTS_DIR / "vectorizer.joblib")

    trained_at = datetime.now(timezone.utc).isoformat()
    metadata = {
        "selected_model": best["name"],
        "algorithm": best["name"],
        "trained_at": trained_at,
        "dataset_size": int(len(df)),
        "train_size": int(len(X_train_text)),
        "test_size": int(len(X_test_text)),
        "categories": labels,
        "accuracy": best["accuracy"],
        "macro_f1": best["macro_f1"],
        "tfidf_features": int(len(vectorizer.get_feature_names_out())),
        "ngram_range": [1, 2],
    }

    def _strip_estimator(res: dict) -> dict:
        return {k: v for k, v in res.items() if k != "estimator"}

    evaluation_report = {
        "trained_at": trained_at,
        "dataset_size": int(len(df)),
        "train_size": int(len(X_train_text)),
        "test_size": int(len(X_test_text)),
        "categories": labels,
        "selected_model": best["name"],
        "models": [
            _strip_estimator(nb_result),
            _strip_estimator(svm_result),
        ],
    }

    (ARTIFACTS_DIR / "metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    (ARTIFACTS_DIR / "evaluation_report.json").write_text(
        json.dumps(evaluation_report, indent=2), encoding="utf-8"
    )

    print("=== FixSense ML Training Complete ===")
    print(f"Dataset: {len(df)} unique samples ({len(X_train_text)} train / {len(X_test_text)} test)")
    print(f"TF-IDF features: {len(vectorizer.get_feature_names_out())}")
    for r in candidates:
        print(
            f"  - {r['name']}: Accuracy={r['accuracy']:.4f}, "
            f"Macro-F1={r['macro_f1']:.4f}, CV-F1={r['cv_macro_f1_mean']:.4f}"
        )
    print(f"Selected winner: {best['name']} (saved to {ARTIFACTS_DIR})")
    return evaluation_report


if __name__ == "__main__":
    train_pipeline()
