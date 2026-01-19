"""Database configuration for Azure Cosmos DB for MongoDB.

Best Practices for Cosmos DB for MongoDB (from Microsoft docs):
- Always use TLS/SSL (ssl=true or tls=true)
- Use connection string from Azure Portal
- Enable retryWrites for automatic retry on transient failures
- Set appropriate timeouts for serverless environments
- Reuse MongoClient instance (singleton pattern)
- Port 10255 for Cosmos DB (not standard 27017)

Connection string sources (in order of priority):
1. DATABASE_URL environment variable
2. Key Vault secret (if KEY_VAULT_URL is set)
3. Individual COSMOSDB_* environment variables

Usage (sync - for workers/scripts):
    from project_shared.db import init_database, get_database

    # At app startup
    init_database()

    # Get database
    db = get_database()

Usage (async - for FastAPI):
    from project_shared.db import init_async_database, get_async_database, close_async_database

    # At app startup (lifespan)
    await init_async_database()

    # Get database
    db = get_async_database()
    docs = await db["collection"].find({}).to_list(100)

    # At shutdown
    close_async_database()
"""

import logging
import os
from typing import ClassVar
from urllib.parse import quote_plus

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import ConnectionFailure

logger = logging.getLogger(__name__)


# Default connection options for Cosmos DB for MongoDB
# https://learn.microsoft.com/en-us/azure/cosmos-db/mongodb/connect-account
DEFAULT_OPTIONS = {
    "tls": True,  # Required for Cosmos DB
    "retryWrites": False,  # Cosmos DB for MongoDB doesn't support retryWrites
    "retryReads": True,  # Retry reads on transient failures
    "maxPoolSize": 100,  # Connection pool size
    "minPoolSize": 0,  # Min connections (0 for serverless)
    "maxIdleTimeMS": 120000,  # Close idle connections after 2 min
    "connectTimeoutMS": 30000,  # Connection timeout 30s
    "serverSelectionTimeoutMS": 30000,  # Server selection timeout 30s
    "socketTimeoutMS": 360000,  # Socket timeout 6 min (for long queries)
    "appName": "backend",  # Logged in Azure Portal
    "directConnection": True,  # Direct connection to Cosmos DB
}


class DatabaseConfig:
    """Database configuration and connection management.

    Implements singleton pattern for MongoClient to ensure connection reuse.
    Configured for Azure Cosmos DB for MongoDB with appropriate settings.
    """

    _client: ClassVar[MongoClient | None] = None
    _database: ClassVar[Database | None] = None

    @classmethod
    def get_connection_string(cls) -> str:
        """Get MongoDB connection string from environment or Key Vault.

        Sources (in order of priority):
        1. DATABASE_URL environment variable (for local dev or direct config)
        2. COSMOSDB_CONNECTION_STRING environment variable
        3. Individual components: COSMOSDB_HOST, COSMOSDB_USERNAME, COSMOSDB_PASSWORD

        Cosmos DB connection string format:
        mongodb://username:password@host:10255/?ssl=true&replicaSet=globaldb
        """
        # Try simple DATABASE_URL first
        conn_str = os.getenv("DATABASE_URL")
        if conn_str:
            return conn_str

        # Try Azure-style naming
        conn_str = os.getenv("COSMOSDB_CONNECTION_STRING")
        if conn_str:
            return conn_str

        # Build from individual components
        host = os.getenv("COSMOSDB_HOST", "localhost")
        port = os.getenv("COSMOSDB_PORT", "10255")  # Cosmos DB uses 10255
        username = os.getenv("COSMOSDB_USERNAME", "")
        password = os.getenv("COSMOSDB_PASSWORD", "")

        # For local development without auth
        if not username:
            return f"mongodb://{host}:{port}/"

        # Percent-encode username/password (required for special chars)
        encoded_user = quote_plus(username)
        encoded_pass = quote_plus(password)

        # Build Cosmos DB connection string
        return (
            f"mongodb://{encoded_user}:{encoded_pass}@{host}:{port}/"
            f"?ssl=true&replicaSet=globaldb&retrywrites=false"
        )

    @classmethod
    def get_database_name(cls) -> str:
        """Get database name from environment."""
        return os.getenv("DATABASE_NAME", "") or os.getenv("COSMOSDB_DATABASE", "app")

    @classmethod
    def connect(cls) -> Database:
        """Connect to Cosmos DB for MongoDB.

        Uses singleton pattern - returns cached connection if already connected.
        Configures client with optimal settings for Cosmos DB.

        Returns:
            Database instance ready for operations

        Raises:
            ConnectionFailure: If unable to connect to database
        """
        if cls._database is not None:
            return cls._database

        conn_str = cls.get_connection_string()
        db_name = cls.get_database_name()

        logger.info(f"Connecting to Cosmos DB for MongoDB, database: {db_name}")

        # Create MongoClient with Cosmos DB optimized settings
        cls._client = MongoClient(conn_str, **DEFAULT_OPTIONS)

        # Verify connection with ping (lightweight check)
        try:
            cls._client.admin.command("ping")
            logger.info("Successfully connected to Cosmos DB for MongoDB")
        except ConnectionFailure as e:
            logger.error(f"Failed to connect to Cosmos DB: {e}")
            cls._client = None
            raise

        cls._database = cls._client[db_name]
        return cls._database

    @classmethod
    def disconnect(cls) -> None:
        """Close MongoDB connection gracefully."""
        if cls._client is not None:
            logger.info("Closing Cosmos DB connection")
            cls._client.close()
            cls._client = None
            cls._database = None

    @classmethod
    def get_database(cls) -> Database:
        """Get current database connection, connecting if needed."""
        if cls._database is None:
            return cls.connect()
        return cls._database

    @classmethod
    def is_connected(cls) -> bool:
        """Check if database is connected."""
        return cls._client is not None and cls._database is not None


def get_database() -> Database:
    """Get MongoDB database instance."""
    return DatabaseConfig.get_database()


def init_database() -> Database:
    """Initialize database connection.

    Call this at application startup:
        from project_shared.db import init_database
        db = init_database()

    Returns:
        Database instance

    Raises:
        ConnectionFailure: If unable to connect to database
    """
    db = DatabaseConfig.connect()
    return db


def close_database() -> None:
    """Close database connection.

    Call this at application shutdown.
    """
    DatabaseConfig.disconnect()


# =============================================================================
# ASYNC DATABASE (Motor) - For FastAPI and async services
# =============================================================================


class AsyncDatabaseConfig:
    """Async database configuration using Motor for FastAPI.

    Implements singleton pattern for AsyncIOMotorClient.
    """

    _client: ClassVar[AsyncIOMotorClient | None] = None
    _database: ClassVar[AsyncIOMotorDatabase | None] = None

    @classmethod
    def get_connection_string(cls) -> str:
        """Get connection string (reuses sync config logic)."""
        return DatabaseConfig.get_connection_string()

    @classmethod
    def get_database_name(cls) -> str:
        """Get database name (reuses sync config logic)."""
        return DatabaseConfig.get_database_name()

    @classmethod
    async def connect(cls) -> AsyncIOMotorDatabase:
        """Connect to Cosmos DB using Motor (async)."""
        if cls._database is not None:
            return cls._database

        conn_str = cls.get_connection_string()
        db_name = cls.get_database_name()

        logger.info(f"Connecting to Cosmos DB (async), database: {db_name}")

        cls._client = AsyncIOMotorClient(conn_str, **DEFAULT_OPTIONS)

        # Verify connection
        await cls._client.admin.command("ping")
        logger.info("Successfully connected to Cosmos DB (async)")

        cls._database = cls._client[db_name]
        return cls._database

    @classmethod
    def disconnect(cls) -> None:
        """Close async connection."""
        if cls._client is not None:
            logger.info("Closing Cosmos DB async connection")
            cls._client.close()
            cls._client = None
            cls._database = None

    @classmethod
    def get_database(cls) -> AsyncIOMotorDatabase:
        """Get async database (must call connect first)."""
        if cls._database is None:
            raise RuntimeError("Async database not initialized. Call init_async_database() first.")
        return cls._database

    @classmethod
    def is_connected(cls) -> bool:
        """Check if async database is connected."""
        return cls._client is not None and cls._database is not None


async def init_async_database() -> AsyncIOMotorDatabase:
    """Initialize async database connection for FastAPI.

    Usage in FastAPI lifespan:
        @asynccontextmanager
        async def lifespan(app: FastAPI):
            await init_async_database()
            yield
            close_async_database()
    """
    return await AsyncDatabaseConfig.connect()


def get_async_database() -> AsyncIOMotorDatabase:
    """Get async database instance."""
    return AsyncDatabaseConfig.get_database()


def close_async_database() -> None:
    """Close async database connection."""
    AsyncDatabaseConfig.disconnect()
