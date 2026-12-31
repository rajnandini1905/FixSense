"""ML prediction, model info, and evaluation report router."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.deps import get_current_user, require_manager
from app.models.user import User
from app.schemas.ml import ModelInfoResponse, PredictRequest, PredictResponse
from app.services.ml_inference import ml_service
from app.services.urgency import detect_urgency

router = APIRouter(prefix="/api/ml", tags=["Machine Learning"])


@router.post("/predict", response_model=PredictResponse)
def predict_complaint_category(
    payload: PredictRequest,
    _user: User = Depends(get_current_user),
):
    try:
        result = ml_service.predict(payload.title, payload.description)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"ML model unavailable: {exc}",
        )
    urgency_level, urgency_reasons = detect_urgency(payload.title, payload.description)
    return PredictResponse(
        **result,
        urgency=urgency_level.value,
        urgency_reasons=urgency_reasons,
    )


@router.get("/model-info", response_model=ModelInfoResponse)
def get_model_info(_user: User = Depends(get_current_user)):
    info = ml_service.get_model_info()
    if not info["loaded"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ml_service.load_error or "ML model not loaded",
        )
    return ModelInfoResponse(
        model_name=info["model_name"],
        algorithm=info["algorithm"],
        trained_at=info["trained_at"],
        dataset_size=info["dataset_size"],
        categories=info["categories"],
        confidence_threshold=info["confidence_threshold"],
        accuracy=info["accuracy"],
        macro_f1=info["macro_f1"],
    )


@router.get("/evaluation")
def get_evaluation_report(_manager: User = Depends(require_manager)):
    if not ml_service.loaded:
        ml_service.load()
    if not ml_service.evaluation_report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation report not found. Run `python -m ml.train`.",
        )
    return ml_service.evaluation_report
