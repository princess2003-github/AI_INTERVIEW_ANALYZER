"""REST endpoints for LSTM emerging skill demand forecasting (Module 4)."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.skills import SkillPredictionSummary
from backend.app.services.prediction_service import (
    get_skill_prediction_detail,
    list_predicted_skills,
    retrain_lstm_from_db,
)

router = APIRouter(prefix="/api/predictions", tags=["LSTM Skill Forecasting"])


@router.get("/overview")
def get_predictions_overview(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """List all skills forecasted by the PyTorch LSTM along with MAE/RMSE/baseline metrics."""
    return list_predicted_skills(db)


@router.get("/skill/{skill_name}", response_model=SkillPredictionSummary)
def get_prediction_for_skill(
    skill_name: str,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """Get actual vs. LSTM-predicted trajectory and baseline metrics for a single skill."""
    detail = get_skill_prediction_detail(db, skill_name)
    if not detail:
        raise HTTPException(
            status_code=404,
            detail=f"No LSTM forecast found for skill '{skill_name}'.",
        )
    return detail


@router.post("/retrain")
def retrain_lstm_model(
    horizon: int = Query(default=8, ge=2, le=24),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """Retrain the PyTorch LSTM forecaster on current historical demand records."""
    report = retrain_lstm_from_db(db, horizon=horizon)
    return {
        "message": "LSTM model retrained and evaluated successfully.",
        "model_architecture": report["model_architecture"],
        "num_skills_trained": report["num_skills_trained"],
        "overall_metrics": report["overall_metrics"],
    }

