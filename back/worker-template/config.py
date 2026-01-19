"""Worker service configuration."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Environment
    environment: str = Field(default="dev", alias="ENVIRONMENT")

    # Database - handled by project_shared via KEY_VAULT_URI
    database_name: str = Field(default="myapp_dev", alias="DATABASE_NAME")

    # Azure Key Vault (for secrets - database URL, etc.)
    key_vault_url: str = Field(default="", alias="KEY_VAULT_URI")

    # Azure Storage (for queues)
    storage_account_name: str = Field(default="", alias="STORAGE_ACCOUNT_NAME")

    # Azure Managed Identity
    azure_client_id: str = Field(default="", alias="AZURE_CLIENT_ID")

    # Worker settings
    worker_concurrency: int = Field(default=2, alias="WORKER_CONCURRENCY")

    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.environment in ("production", "prod")


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
