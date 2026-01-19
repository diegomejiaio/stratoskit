"""BFF Configuration."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """BFF service configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_env: str = Field(default="dev", description="Environment: dev, staging, prod")
    log_level: str = Field(default="INFO", description="Logging level")

    # Development Mode - bypasses Clerk auth, uses mock tenant/user
    dev_mode: bool = Field(
        default=False,
        description="Enable dev mode to bypass authentication (NEVER enable in production)",
    )
    dev_default_tenant: str = Field(
        default="tnnt-dev-tenant",
        description="Default tenant ID when dev_mode=true",
    )
    dev_default_user: str = Field(
        default="user_dev_001",
        description="Default user ID when dev_mode=true",
    )
    dev_default_role: str = Field(
        default="master",
        description="Default role when dev_mode=true",
    )

    # Database is handled by project_shared - uses DATABASE_URL and DATABASE_NAME env vars

    # Azure Key Vault (for secrets in production)
    key_vault_url: str = Field(
        default="",
        description="Azure Key Vault URL for retrieving secrets",
    )

    # Clerk Authentication
    clerk_secret_key: str = Field(
        default="",
        description="Clerk secret key for JWT verification (required when dev_mode=false)",
    )
    clerk_webhook_secret: str = Field(
        default="",
        description="Clerk webhook signing secret for verifying webhook payloads",
    )

    # Flag to indicate if we should load secrets from Key Vault
    _clerk_key_loaded: bool = False

    # Internal API Key for service-to-service communication
    internal_api_key: str = Field(default="dev-internal-key")

    # Azure Storage (Queues)
    storage_account_name: str = Field(
        default="",
        description="Azure Storage account name for queue operations",
    )

    # CORS Configuration
    enable_cors: bool = Field(
        default=True,
        description="Enable CORS middleware",
    )
    allowed_origins: list[str] = Field(
        default=[
            "http://localhost:3000",
        ],
        description="List of allowed CORS origins (use ['*'] for development only)",
    )


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
