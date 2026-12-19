"""REST endpoints for personalized performance reports and analytics dashboard (Modules 8 & 9)."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user
from backend.app.database.session import get_db
from backend.app.models.interview import InterviewSession, PerformanceReport
from backend.app.models.user import User
from backend.app.schemas.interview import PerformanceReportOut
from backend.app.services.report_service import (
    generate_performance_report,
    get_dashboard_analytics,
)

router = APIRouter(prefix="/api", tags=["Reports & Analytics"])


@router.get("/reports", response_model=List[PerformanceReportOut])
def list_my_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all generated performance reports for the authenticated user."""
    reports = db.scalars(
        select(PerformanceReport)
        .where(PerformanceReport.user_id == current_user.id)
        .order_by(desc(PerformanceReport.created_at))
    ).all()
    return reports


@router.get("/reports/session/{session_id}", response_model=PerformanceReportOut)
def get_or_create_session_report(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve (or generate on demand) the personalized report for an interview session."""
    session = db.scalar(
        select(InterviewSession).where(
            InterviewSession.id == session_id, InterviewSession.user_id == current_user.id
        )
    )
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    return generate_performance_report(db, session_id)


@router.get("/analytics/dashboard")
def get_analytics_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all KPIs, market skill demand, LSTM highlights, skill gaps, and interview trends."""
    return get_dashboard_analytics(db, current_user.id)

