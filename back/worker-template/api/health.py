"""Health check endpoint."""

from fastapi import APIRouter

from database import get_database

router = APIRouter()


@router.get("/health")
async def health_check():
    """Check worker service health."""
    try:
        db = get_database()
        await db.command("ping")
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    return {
        "status": "healthy" if db_status == "connected" else "degraded",
        "service": "worker-template",
        "database": db_status,
    }
