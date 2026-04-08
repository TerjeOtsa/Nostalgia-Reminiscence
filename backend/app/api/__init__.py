"""API package - FastAPI route definitions."""

from fastapi import APIRouter

from app.api.routes import upload, jobs, albums, health

router = APIRouter()

router.include_router(health.router, tags=["health"])
router.include_router(upload.router, prefix="/upload", tags=["upload"])
router.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
router.include_router(albums.router, prefix="/albums", tags=["albums"])
