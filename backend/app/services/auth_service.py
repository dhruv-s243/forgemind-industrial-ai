from datetime import UTC, datetime

import jwt
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.permissions import RoleName
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import Role, RolePermission, User, UserSession
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.services.audit_service import record_audit_log


def serialize_user(user: User) -> UserResponse:
    perms = sorted({rp.permission.code for rp in user.role.permissions}) if user.role else []
    return UserResponse(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        role=user.role.name if user.role else RoleName.VIEWER.value,
        permissions=perms,
        department=user.department,
        is_active=user.is_active,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


async def _load_user_with_perms(db: AsyncSession, user_id: str) -> User | None:
    stmt = (
        select(User)
        .options(
            selectinload(User.role).selectinload(Role.permissions).selectinload(RolePermission.permission)
        )
        .where(User.id == user_id)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def register_user(
    db: AsyncSession,
    payload: UserRegisterRequest,
    ip_address: str | None = None,
) -> UserResponse:
    existing = (
        await db.execute(
            select(User).where(
                (func.lower(User.email) == payload.email.lower())
                | (func.lower(User.username) == payload.username.lower())
            )
        )
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email or username already exists.",
        )

    # New self-registered users default to Viewer role for least-privilege security
    viewer_role = (
        await db.execute(select(Role).where(Role.name == RoleName.VIEWER.value))
    ).scalar_one_or_none()
    if not viewer_role:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="RBAC roles are not initialized.",
        )

    user = User(
        email=payload.email.lower(),
        username=payload.username,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role_id=viewer_role.id,
        department=payload.department,
        is_active=True,
    )
    db.add(user)
    await db.flush()

    await record_audit_log(
        db,
        action="user.register",
        resource_type="user",
        user_id=user.id,
        username=user.username,
        resource_id=user.id,
        ip_address=ip_address,
        details={"role": RoleName.VIEWER.value, "department": user.department},
    )
    await db.commit()

    loaded = await _load_user_with_perms(db, user.id)
    assert loaded is not None
    return serialize_user(loaded)


async def authenticate_user(
    db: AsyncSession,
    payload: UserLoginRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> TokenResponse:
    identifier = payload.username_or_email.strip().lower()
    stmt = (
        select(User)
        .options(
            selectinload(User.role).selectinload(Role.permissions).selectinload(RolePermission.permission)
        )
        .where((func.lower(User.email) == identifier) | (func.lower(User.username) == identifier))
    )
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.hashed_password):
        await record_audit_log(
            db,
            action="auth.login_failed",
            resource_type="auth",
            username=payload.username_or_email,
            ip_address=ip_address,
            status="failure",
            details={"reason": "invalid_credentials"},
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled. Contact an administrator.",
        )

    settings = get_settings()
    access_token, _, _ = create_access_token(user.id, user.role.name, user.username)
    refresh_token, refresh_jti, refresh_exp = create_refresh_token(user.id, user.role.name, user.username)

    user.last_login_at = datetime.now(UTC)
    session = UserSession(
        user_id=user.id,
        refresh_token_jti=refresh_jti,
        ip_address=ip_address,
        user_agent=user_agent,
        expires_at=refresh_exp,
    )
    db.add(session)
    await record_audit_log(
        db,
        action="auth.login",
        resource_type="auth",
        user_id=user.id,
        username=user.username,
        resource_id=session.id,
        ip_address=ip_address,
    )
    await db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=serialize_user(user),
    )


async def refresh_user_tokens(
    db: AsyncSession,
    refresh_token: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> TokenResponse:
    try:
        payload = decode_token(refresh_token)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        ) from exc

    if payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type.")

    jti = payload.get("jti")
    user_id = payload.get("sub")
    session = (
        await db.execute(select(UserSession).where(UserSession.refresh_token_jti == jti))
    ).scalar_one_or_none()
    if not session or session.revoked_at is not None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been revoked or does not exist.",
        )

    user = await _load_user_with_perms(db, str(user_id))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User unavailable.")

    # Rotate refresh token
    session.revoked_at = datetime.now(UTC)
    settings = get_settings()
    access_token, _, _ = create_access_token(user.id, user.role.name, user.username)
    new_refresh, new_jti, new_exp = create_refresh_token(user.id, user.role.name, user.username)
    db.add(
        UserSession(
            user_id=user.id,
            refresh_token_jti=new_jti,
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=new_exp,
        )
    )
    await db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        expires_in=settings.access_token_expire_minutes * 60,
        user=serialize_user(user),
    )


async def logout_session(db: AsyncSession, refresh_token: str, user: User) -> None:
    try:
        payload = decode_token(refresh_token)
        jti = payload.get("jti")
        session = (
            await db.execute(
                select(UserSession).where(
                    UserSession.refresh_token_jti == jti, UserSession.user_id == user.id
                )
            )
        ).scalar_one_or_none()
        if session and session.revoked_at is None:
            session.revoked_at = datetime.now(UTC)
    except jwt.PyJWTError:
        pass
    await record_audit_log(
        db,
        action="auth.logout",
        resource_type="auth",
        user_id=user.id,
        username=user.username,
    )
    await db.commit()


async def update_user_profile(
    db: AsyncSession,
    user: User,
    payload: UserProfileUpdateRequest,
) -> UserResponse:
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.department is not None:
        user.department = payload.department
    if payload.password is not None:
        user.hashed_password = hash_password(payload.password)

    await record_audit_log(
        db,
        action="user.profile_update",
        resource_type="user",
        user_id=user.id,
        username=user.username,
        resource_id=user.id,
    )
    await db.commit()
    loaded = await _load_user_with_perms(db, user.id)
    assert loaded is not None
    return serialize_user(loaded)
