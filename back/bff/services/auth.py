"""Authentication service for BFF.

Provides FastAPI dependencies to extract and validate authentication context.

In DEV_MODE=true:
- X-Dev-Tenant header is read to determine tenant (optional, defaults to dev_default_tenant)
- No JWT validation is performed
- Returns dev default user/role from settings

In DEV_MODE=false (production):
- JWT Bearer token is validated via Clerk SDK
- tenant_id, user_id, role are extracted from JWT claims
- X-Dev-Tenant header is completely ignored
"""

from typing import Annotated

import structlog
from fastapi import Depends, Header, HTTPException, Request, status

from config import Settings, get_settings
from project_shared import AuthContext
from project_shared.constants import UserRole

logger = structlog.get_logger(__name__)


async def get_auth_context(
    request: Request,
    settings: Annotated[Settings, Depends(get_settings)],
    x_dev_tenant: Annotated[str | None, Header()] = None,
    x_tenant_context: Annotated[str | None, Header()] = None,
) -> AuthContext:
    """
    FastAPI dependency to get the authenticated user context.

    In dev mode:
        - Uses X-Dev-Tenant header if provided, otherwise dev_default_tenant
        - Master role can use X-Tenant-Context to switch tenants
        - Returns dev default user and role
        - No JWT validation

    In production mode:
        - Validates JWT Bearer token via Clerk
        - Extracts tenant_id, user_id, role from claims
        - Master role can use X-Tenant-Context to switch tenants
        - Ignores X-Dev-Tenant header completely

    Raises:
        HTTPException 401: If token is missing or invalid (prod mode only)
    """
    if settings.dev_mode:
        role = UserRole(settings.dev_default_role)

        # In dev mode, Master can use X-Tenant-Context to switch tenants
        if role == UserRole.MASTER and x_tenant_context:
            tenant_id = x_tenant_context
        else:
            tenant_id = x_dev_tenant or settings.dev_default_tenant

        logger.debug(
            "dev_mode_auth",
            tenant_id=tenant_id,
            user_id=settings.dev_default_user,
            role=role.value,
            x_dev_tenant_provided=x_dev_tenant is not None,
            x_tenant_context_provided=x_tenant_context is not None,
        )
        return AuthContext(
            tenant_id=tenant_id,
            user_id=settings.dev_default_user,
            role=role,
            is_dev_mode=True,
        )

    # Production mode - validate JWT via Clerk
    # TODO: Implement Clerk JWT validation
    # return await verify_clerk_jwt(request, settings)
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Production authentication not implemented. Set DEV_MODE=true for development.",
    )


async def get_admin_auth_context(
    auth: Annotated[AuthContext, Depends(get_auth_context)],
) -> AuthContext:
    """
    FastAPI dependency requiring admin or master role.

    Use for endpoints that should only be accessible by tenant admins
    or platform staff (master role).

    Raises:
        HTTPException 403: If user is not admin or master
    """
    if not auth.can_manage_tenant:
        logger.warning(
            "forbidden_admin_access",
            user_id=auth.user_id,
            tenant_id=auth.tenant_id,
            role=auth.role.value,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin or master role required",
        )
    return auth


async def get_master_auth_context(
    auth: Annotated[AuthContext, Depends(get_auth_context)],
) -> AuthContext:
    """
    FastAPI dependency requiring master (platform staff) role.

    Use for endpoints that should only be accessible by platform employees,
    such as tenant management or cross-tenant operations.

    Raises:
        HTTPException 403: If user is not master
    """
    if not auth.is_master:
        logger.warning(
            "forbidden_master_access",
            user_id=auth.user_id,
            tenant_id=auth.tenant_id,
            role=auth.role.value,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Master role required",
        )
    return auth


# Convenience type aliases for FastAPI Depends
Auth = Annotated[AuthContext, Depends(get_auth_context)]
AdminAuth = Annotated[AuthContext, Depends(get_admin_auth_context)]
MasterAuth = Annotated[AuthContext, Depends(get_master_auth_context)]
