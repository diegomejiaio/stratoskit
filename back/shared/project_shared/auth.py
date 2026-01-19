"""Authentication context models for cross-service auth handling."""

from dataclasses import dataclass, field

from .constants import UserRole


@dataclass(frozen=True, slots=True)
class AuthContext:
    """
    Immutable authentication context representing the authenticated user.

    This dataclass is used across all services to represent the current
    authenticated user and their permissions. It is created by the auth
    middleware/dependency and passed through the request lifecycle.

    Attributes:
        tenant_id: The tenant ID the user is acting within.
        user_id: The Clerk user ID (or dev mock ID).
        role: The user's role within the tenant (master, admin, member).
        is_dev_mode: True if this context was created from dev mode defaults.

    Usage:
        # In FastAPI dependency
        auth = await get_auth_context(request, settings)

        # Access properties
        if auth.is_master:
            # Allow cross-tenant access
            pass
    """

    tenant_id: str
    user_id: str
    role: UserRole
    is_dev_mode: bool = field(default=False)

    @property
    def is_master(self) -> bool:
        """Check if user is a platform administrator (master role)."""
        return self.role == UserRole.MASTER

    @property
    def is_admin(self) -> bool:
        """Check if user is a tenant administrator."""
        return self.role == UserRole.ADMIN

    @property
    def is_member(self) -> bool:
        """Check if user is a regular tenant member."""
        return self.role == UserRole.MEMBER

    @property
    def can_manage_tenant(self) -> bool:
        """Check if user can manage tenant settings."""
        return self.role in (UserRole.MASTER, UserRole.ADMIN)

    def can_access_tenant(self, target_tenant_id: str) -> bool:
        """
        Check if user can access a specific tenant.

        Masters can access any tenant.
        Other roles can only access their own tenant.
        """
        if self.is_master:
            return True
        return self.tenant_id == target_tenant_id
