from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import AuthenticatedUser, get_current_auth
from app.database.session import get_db
from app.models.user import UserSession
from app.schemas.auth import (
    RefreshTokenRequest,
    SessionResponse,
    TokenResponse,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import (
    authenticate_user,
    logout_session,
    refresh_user_tokens,
    register_user,
    serialize_user,
    update_user_profile,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: UserRegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    ip = request.client.host if request.client else None
    return await register_user(db, payload, ip_address=ip)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: UserLoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return await authenticate_user(db, payload, ip_address=ip, user_agent=ua)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    payload: RefreshTokenRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return await refresh_user_tokens(db, payload.refresh_token, ip_address=ip, user_agent=ua)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    payload: RefreshTokenRequest,
    auth: AuthenticatedUser = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    await logout_session(db, payload.refresh_token, auth.user)
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserResponse)
async def get_me(auth: AuthenticatedUser = Depends(get_current_auth)) -> UserResponse:
    return serialize_user(auth.user)


@router.patch("/me", response_model=UserResponse)
async def patch_me(
    payload: UserProfileUpdateRequest,
    auth: AuthenticatedUser = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    return await update_user_profile(db, auth.user, payload)


@router.get("/sessions", response_model=list[SessionResponse])
async def list_my_sessions(
    auth: AuthenticatedUser = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> list[SessionResponse]:
    stmt = (
        select(UserSession)
        .where(UserSession.user_id == auth.user.id)
        .order_by(UserSession.created_at.desc())
        .limit(25)
    )
    sessions = (await db.execute(stmt)).scalars().all()
    return [SessionResponse.model_validate(s) for s in sessions]


@router.delete("/sessions/{session_id}", response_model=MessageResponse)
async def revoke_session(
    session_id: str,
    auth: AuthenticatedUser = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    session = (
        await db.execute(
            select(UserSession).where(UserSession.id == session_id, UserSession.user_id == auth.user.id)
        )
    ).scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    session.revoked_at = datetime.now(UTC)
    await db.commit()
    return MessageResponse(message="Session revoked.")
