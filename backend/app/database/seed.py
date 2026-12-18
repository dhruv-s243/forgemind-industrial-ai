from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.permissions import ROLE_DESCRIPTIONS, ROLE_PERMISSIONS, PermissionCode, RoleName
from app.core.security import hash_password
from app.models.operations import SystemSetting
from app.models.sap import SAPConfiguration
from app.models.user import Permission, Role, RolePermission, User


async def seed_initial_data(db: AsyncSession) -> None:
    """Idempotently seed RBAC roles, permissions, bootstrap admin, SAP config, and defaults."""
    settings = get_settings()

    # 1. Seed permissions
    perm_map: dict[str, Permission] = {}
    existing_perms = (await db.execute(select(Permission))).scalars().all()
    for p in existing_perms:
        perm_map[p.code] = p

    for code in PermissionCode:
        if code.value not in perm_map:
            perm = Permission(code=code.value, description=f"Permission for {code.value}")
            db.add(perm)
            await db.flush()
            perm_map[code.value] = perm

    # 2. Seed roles and role-permission mappings
    role_map: dict[str, Role] = {}
    existing_roles = (await db.execute(select(Role))).scalars().all()
    for r in existing_roles:
        role_map[r.name] = r

    for role_name in RoleName:
        if role_name.value not in role_map:
            role = Role(
                name=role_name.value,
                description=ROLE_DESCRIPTIONS.get(role_name, ""),
            )
            db.add(role)
            await db.flush()
            role_map[role_name.value] = role

        role_obj = role_map[role_name.value]
        existing_rp = (
            (await db.execute(select(RolePermission).where(RolePermission.role_id == role_obj.id)))
            .scalars()
            .all()
        )
        existing_perm_ids = {rp.permission_id for rp in existing_rp}
        for pcode in ROLE_PERMISSIONS[role_name]:
            perm_obj = perm_map[pcode.value]
            if perm_obj.id not in existing_perm_ids:
                db.add(RolePermission(role_id=role_obj.id, permission_id=perm_obj.id))

    # 3. Bootstrap Admin user if not present
    admin_exists = (
        await db.execute(
            select(User).where(
                (User.username == settings.bootstrap_admin_username)
                | (User.email == settings.bootstrap_admin_email)
            )
        )
    ).scalar_one_or_none()
    if not admin_exists:
        admin_user = User(
            email=settings.bootstrap_admin_email,
            username=settings.bootstrap_admin_username,
            full_name="Platform Administrator",
            hashed_password=hash_password(settings.bootstrap_admin_password),
            role_id=role_map[RoleName.ADMIN.value].id,
            department="Enterprise IT & AI",
            is_active=True,
        )
        db.add(admin_user)

    # 4. Default SAP Configuration
    sap_cfg = (
        await db.execute(select(SAPConfiguration).where(SAPConfiguration.is_active.is_(True)))
    ).scalar_one_or_none()
    if not sap_cfg:
        db.add(
            SAPConfiguration(
                name="Default SAP S/4HANA Profile",
                adapter_mode=settings.sap_adapter_mode,
                base_url=settings.sap_base_url,
                auth_type=settings.sap_auth_type,
                sap_client=settings.sap_client,
                timeout_seconds=settings.sap_timeout_seconds,
                max_retries=settings.sap_max_retries,
                mm_service_path=settings.sap_mm_service_path,
                pp_service_path=settings.sap_pp_service_path,
                pm_service_path=settings.sap_pm_service_path,
                is_active=True,
                last_health_status="ready" if settings.sap_adapter_mode == "mock" else "untested",
            )
        )

    # 5. Default System Settings
    defaults = {
        "ai_config": {
            "llm_provider": settings.llm_provider,
            "llm_model": settings.llm_model,
            "embedding_provider": settings.embedding_provider,
            "embedding_model": settings.embedding_model,
            "default_chunk_size": settings.default_chunk_size,
            "default_chunk_overlap": settings.default_chunk_overlap,
            "rag_top_k": settings.rag_top_k,
            "rag_min_score": settings.rag_min_score,
        },
        "ocr_config": {
            "ocr_provider": settings.ocr_provider,
            "max_upload_size_mb": settings.max_upload_size_mb,
        },
    }
    for key, val in defaults.items():
        existing_setting = (
            await db.execute(select(SystemSetting).where(SystemSetting.key == key))
        ).scalar_one_or_none()
        if not existing_setting:
            db.add(SystemSetting(key=key, value_json=val, description=f"Platform {key}"))

    await db.commit()
