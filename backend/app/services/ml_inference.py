"""ML inference service loading the trained Scikit-learn model & TF-IDF vectorizer."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

import joblib
import numpy as np

from app.core.config import BACKEND_DIR, settings

# Ensure ml.preprocessing can be imported for text cleaning
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


class MLInferenceService:
    """Singleton wrapper around the persisted FixSense complaint classifier."""

    def __init__(self) -> None:
        self.model = None
        self.vectorizer = None
        self.metadata: dict = {}
        self.evaluation_report: dict = {}
        self.loaded: bool = False
        self.load_error: Optional[str] = None

    def load(self) -> bool:
        artifacts_dir = settings.ml_artifacts_path
        model_path = artifacts_dir / "model.joblib"
        vec_path = artifacts_dir / "vectorizer.joblib"
        meta_path = artifacts_dir / "metadata.json"
        eval_path = artifacts_dir / "evaluation_report.json"

        try:
            if not model_path.exists() or not vec_path.exists():
                self.loaded = False
                self.load_error = (
                    f"Trained ML artifacts not found in {artifacts_dir}. "
                    "Run `python -m ml.train` to generate them."
                )
                return False

            self.model = joblib.load(model_path)
            self.vectorizer = joblib.load(vec_path)
            if meta_path.exists():
                self.metadata = json.loads(meta_path.read_text(encoding="utf-8"))
            if eval_path.exists():
                self.evaluation_report = json.loads(eval_path.read_text(encoding="utf-8"))
            self.loaded = True
            self.load_error = None
            return True
        except Exception as exc:  # pragma: no cover - defensive
            self.loaded = False
            self.load_error = str(exc)
            return False

    def _clean(self, text: str) -> str:
        from ml.preprocessing import clean_text

        return clean_text(text)

    def predict(self, title: str, description: str) -> dict:
        if not self.loaded:
            if not self.load():
                raise RuntimeError(self.load_error or "ML model is not loaded")

        raw_text = f"{title} {description}".strip()
        cleaned = self._clean(raw_text)
        X = self.vectorizer.transform([cleaned])

        classes: List[str] = list(self.model.classes_)
        predicted_category = str(self.model.predict(X)[0])

        probabilities: Dict[str, float] = {}
        if hasattr(self.model, "predict_proba"):
            probs = self.model.predict_proba(X)[0]
            probabilities = {
                str(cls): round(float(p), 4)
                for cls, p in sorted(zip(classes, probs), key=lambda kv: -kv[1])
            }
            confidence = float(probabilities.get(predicted_category, float(np.max(probs))))
        else:
            # Fallback using softmax over decision_function if a linear model lacks predict_proba
            scores = self.model.decision_function(X)[0]
            exp_scores = np.exp(scores - np.max(scores))
            probs = exp_scores / np.sum(exp_scores)
            probabilities = {
                str(cls): round(float(p), 4)
                for cls, p in sorted(zip(classes, probs), key=lambda kv: -kv[1])
            }
            confidence = float(probabilities.get(predicted_category, 0.0))

        threshold = float(settings.ML_CONFIDENCE_THRESHOLD)
        needs_review = confidence < threshold

        return {
            "predicted_category": predicted_category,
            "confidence": round(confidence, 4),
            "needs_manager_review": needs_review,
            "confidence_threshold": threshold,
            "model_name": self.metadata.get("selected_model", "SVM"),
            "probabilities": probabilities,
            "cleaned_text": cleaned,
        }

    def get_model_info(self) -> dict:
        if not self.loaded:
            self.load()
        return {
            "loaded": self.loaded,
            "model_name": self.metadata.get("selected_model", "Unavailable"),
            "algorithm": self.metadata.get("algorithm", "Unavailable"),
            "trained_at": self.metadata.get("trained_at"),
            "dataset_size": int(self.metadata.get("dataset_size", 0)),
            "categories": list(self.metadata.get("categories", [])),
            "confidence_threshold": float(settings.ML_CONFIDENCE_THRESHOLD),
            "accuracy": float(self.metadata.get("accuracy", 0.0)),
            "macro_f1": float(self.metadata.get("macro_f1", 0.0)),
        }


ml_service = MLInferenceService()
