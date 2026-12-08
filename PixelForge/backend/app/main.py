"""PixelForge FastAPI application entry point.

Run with:  python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
"""
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.app import __version__
from backend.app.config import FRONTEND_DIR
from backend.app.routers import image as image_router
from backend.app.routers import jobs as jobs_router
from backend.app.routers import library as library_router
from backend.app.routers import video as video_router

ALLOWED_HOSTS = {"127.0.0.1", "localhost"}


def _is_local_origin(origin: str) -> bool:
    return (urlsplit(origin).hostname or "") in ALLOWED_HOSTS

app = FastAPI(
    title="PixelForge API",
    version=__version__,
    description="Local-first image and video to pixel art converter.",
)
app.include_router(image_router.router)
app.include_router(video_router.router)
app.include_router(jobs_router.router)
app.include_router(library_router.router)


@app.middleware("http")
async def local_only_guard(request: Request, call_next):
    """Block DNS rebinding (bad Host) and cross-site requests (foreign Origin).

    A web page on another site can send POST requests to localhost. Browsers
    always send an Origin header on those, so a foreign Origin is refused.
    """
    host = request.headers.get("host", "").split(":")[0]
    origin = request.headers.get("origin")
    if host not in ALLOWED_HOSTS or (origin is not None and not _is_local_origin(origin)):
        return JSONResponse(
            status_code=403,
            content={"error": "forbidden_host", "message": "Only local access is allowed."},
        )
    return await call_next(request)


@app.get("/api/health", tags=["system"])
def health() -> dict:
    """Simple liveness check used by the launcher and the frontend."""
    return {"status": "ok", "version": __version__}


# Frontend is mounted last so /api routes take precedence.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
