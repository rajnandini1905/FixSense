"""ML prediction and evaluation schemas."""
from __future__ import annotations

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    title: str = Field(default="", max_length=200)
    description: str = Field(..., min_length=5, max_length=3000)


class PredictResponse(BaseModel):
    predicted_category: str
    confidence: float
    needs_manager_review: bool
    confidence_threshold: float
    model_name: str
    probabilities: Dict[str, float]
    urgency: str
    urgency_reasons: List[str]
    cleaned_text: str


class ModelInfoResponse(BaseModel):
    model_name: str
    algorithm: str
    trained_at: Optional[str] = None
    dataset_size: int
    categories: List[str]
    confidence_threshold: float
    accuracy: float
    macro_f1: float
