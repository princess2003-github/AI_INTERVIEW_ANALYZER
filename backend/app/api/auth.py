"""Authentication and user profile REST endpoints (Module 1)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user
from backend.app.core.security import create_access_token, hash_password, verify_password
from backend.app.database.session import get_db
from backend.app.models.interview import InterviewSession
from backend.app.models.user import User
from backend.app.schemas.auth import (
    AuthTokenResponse,
    PasswordChangeRequest,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserPublic,
    UserRegisterRequest,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    """Register a new student account with Argon2id password hashing."""
    normalized_email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role="student",
        target_role=payload.target_role,
        experience_level=payload.experience_level,
        preferred_languages=["Python"],
        target_skills=[],
        theme_preference="dark",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, {"email": user.email, "role": user.role})
    return AuthTokenResponse(access_token=token, user=UserPublic.model_validate(user))


@router.post("/login", response_model=AuthTokenResponse)
def login_user(payload: UserLoginRequest, db: Session = Depends(get_db)):
    """Authenticate an existing user and issue a JWT bearer token."""
    normalized_email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(user.id, {"email": user.email, "role": user.role})
    return AuthTokenResponse(access_token=token, user=UserPublic.model_validate(user))


@router.post("/logout")
def logout_user(current_user: User = Depends(get_current_user)):
    """Stateless JWT logout confirmation endpoint."""
    return {"message": "Logged out successfully.", "user_id": current_user.id}


@router.get("/me", response_model=UserPublic)
def get_my_profile(current_user: User = Depends(get_current_user)):
    """Return the authenticated user's profile."""
    return UserPublic.model_validate(current_user)


@router.put("/profile", response_model=UserPublic)
def update_my_profile(
    payload: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update profile preferences, target role, languages, and theme."""
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(current_user, field, value)

    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return UserPublic.model_validate(current_user)


@router.post("/change-password")
def change_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change the authenticated user's password after verifying current credentials."""
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )
    current_user.password_hash = hash_password(payload.new_password)
    db.add(current_user)
    db.commit()
    return {"message": "Password updated successfully."}


@router.get("/history-summary")
def get_user_history_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return compact interview history stats for the user's profile page."""
    sessions = db.scalars(
        select(InterviewSession)
        .where(InterviewSession.user_id == current_user.id)
        .order_by(InterviewSession.started_at.desc())
    ).all()
    completed = [s for s in sessions if s.status == "completed" and s.overall_score is not None]
    avg_score = (
        round(sum(s.overall_score for s in completed) / len(completed), 2) if completed else 0.0
    )
    return {
        "total_sessions": len(sessions),
        "completed_sessions": len(completed),
        "average_score": avg_score,
        "recent_sessions": [
            {
                "id": s.id,
                "domain": s.domain,
                "programming_language": s.programming_language,
                "experience_level": s.experience_level,
                "status": s.status,
                "overall_score": s.overall_score,
                "started_at": s.started_at,
            }
            for s in sessions[:10]
        ],
    }

