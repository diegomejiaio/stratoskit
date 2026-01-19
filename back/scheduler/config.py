"""Minimal configuration from environment variables."""

import logging
import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Application settings from environment variables."""

    # Database
    COSMOS_CONNECTION_STRING: str = os.getenv("COSMOS_CONNECTION_STRING", "")
    DATABASE_NAME: str = os.getenv("DATABASE_NAME", "myapp_dev")

    # Azure Storage (for queue)
    STORAGE_ACCOUNT_NAME: str = os.getenv("STORAGE_ACCOUNT_NAME", "")

    # Azure Key Vault
    KEY_VAULT_NAME: str = os.getenv("KEY_VAULT_NAME", "")
    KEY_VAULT_URI: str = os.getenv("KEY_VAULT_URI", "")

    # Managed Identity
    AZURE_CLIENT_ID: str = os.getenv("AZURE_CLIENT_ID", "")

    # Environment
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "dev")
    LOG_LEVEL: int = logging.DEBUG if os.getenv("LOG_LEVEL", "DEBUG") == "DEBUG" else logging.INFO

    def validate(self) -> None:
        """Validate required settings.

        Raises:
            ValueError: If required settings are missing
        """
        # For local dev, we need either connection string or Key Vault
        if not self.COSMOS_CONNECTION_STRING and not self.KEY_VAULT_NAME:
            raise ValueError("Either COSMOS_CONNECTION_STRING or KEY_VAULT_NAME is required")

        if not self.STORAGE_ACCOUNT_NAME:
            raise ValueError("STORAGE_ACCOUNT_NAME is required")


settings = Settings()
