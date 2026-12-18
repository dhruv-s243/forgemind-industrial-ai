import math

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import AuthenticatedUser, require_permission
from app.core.permissions import PermissionCode
from app.database.session import get_db
from app.models.user import Role, RolePermission, User
from app.schemas.auth import UserResponse, UserRoleUpdateRequest, UserStatusUpdateRequest
from app.schemas.common import PaginatedResponse
from app.services.audit_service import record_audit_log
from app.services.auth_service import serialize_user

router = APIRouter(prefix="/users", tags=["Users & RBAC"])


@router.get("", response_model=PaginatedResponse[UserResponse])
async def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    role: str | None = Query(default=None),
    _: AuthenticatedUser = Depends(require_permission(PermissionCode.USERS_READ)),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[UserResponse]:
    base_stmt = select(User).options(
        selectinload(User.role).selectinload(Role.permissions).selectinload(RolePermission.permission)
    )
    count_stmt = select(func.count(User.id))

    if search:
        pattern = f"%{search.strip()}%"
        cond = User.username.ilike(pattern) | User.email.ilike(pattern) | User.full_name.ilike(pattern)
        base_stmt = base_stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    if role:
        role_row = (await db.execute(select(Role).where(Role.name == role))).scalar_one_or_none()
        if role_row:
            base_stmt = base_stmt.where(User.role_id == role_row.id)
            count_stmt = count_stmt.where(User.role_id == role_row.id)
        else:
            return PaginatedResponse(items=[], total=0, page=page, page_size=page_size, pages=0)

    total = (await db.execute(count_stmt)).scalar_one()
    rows = (
        (
            await db.execute(
                base_stmt.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
            )
        )
        .scalars()
        .all()
    )
    return PaginatedResponse(
        items=[serialize_user(u) for u in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )


@router.patch("/{user_id}/role", response_model=UserResponse)
async def update_user_role(
    user_id: str,
    payload: UserRoleUpdateRequest,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.USERS_WRITE)),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    target = (
        await db.execute(
            select(User)
            .options(
                selectinload(User.role).selectinload(Role.permissions).selectinload(RolePermission.permission)
            )
            .where(User.id == user_id)
        )
    ).scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    role_obj = (
        await db.execute(
            select(Role)
            .options(selectinload(Role.permissions).selectinload(RolePermission.permission))
            .where(Role.name == payload.role_name)
        )
    ).scalar_one_or_none()
    if not role_obj:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Role not found.")

    old_role = target.role.name if target.role else None
    target.role_id = role_obj.id
    target.role = role_obj
    await record_audit_log(
        db,
        action="user.role_updated",
        resource_type="user",
        user_id=auth.user.id,
        username=auth.user.username,
        resource_id=target.id,
        details={"target_username": target.username, "old_role": old_role, "new_role": role_obj.name},
    )
    await db.commit()
    return serialize_user(target)


@router.patch("/{user_id}/status", response_model=UserResponse)
async def update_user_status(
    user_id: str,
    payload: UserStatusUpdateRequest,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.USERS_WRITE)),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    if user_id == auth.user.id and not payload.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot disable their own active account.",
        )

    target = (
        await db.execute(
            select(User)
            .options(
                selectinload(User.role).selectinload(Role.permissions).selectinload(RolePermission.permission)
            )
            .where(User.id == user_id)
        )
    ).scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    target.is_active = payload.is_active
    await record_audit_log(
        db,
        action="user.status_updated",
        resource_type="user",
        user_id=auth.user.id,
        username=auth.user.username,
        resource_id=target.id,
        details={"target_username": target.username, "is_active": payload.is_active},
    )
    await db.commit()
    return serialize_user(target)
