"""Video Studio API: upload, preview frame, export (queued job), download."""
import hashlib
import io
import json

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response

from backend.app import config, services, storage
from backend.app.engine import video_engine as ve
from backend.app.schemas import VideoExportRequest, VideoPreviewRequest

router = APIRouter(prefix="/api", tags=["video"])
ALLOWED_EXT = {".mp4", ".mov", ".webm", ".mkv"}
_palette_cache: dict[str, object] = {}
_PALETTE_CACHE_MAX = 16


def _video_path(video_id: str):
    path = storage.video_path(video_id)
    if path is None:
        raise HTTPException(status_code=404, detail="Video tidak ditemukan. Upload ulang file.")
    return path


def _info(path):
    try:
        return ve.probe(path)
    except ve.FFmpegMissingError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except ve.VideoError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/video/upload")
async def upload_video(file: UploadFile = File(...)) -> dict:
    name = file.filename or ""
    ext = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in ALLOWED_EXT:
        raise HTTPException(status_code=400, detail="Format video tidak didukung (mp4, mov, webm, mkv).")
    storage.ensure_dirs()
    tmp = config.UPLOADS_DIR / f".{storage.new_upload_id()}.part"
    try:
        await storage.save_upload(file, tmp, config.MAX_UPLOAD_BYTES)
    except storage.UploadTooLarge as exc:
        raise HTTPException(status_code=413, detail=str(exc))
    try:
        info = ve.probe(tmp)
    except ve.FFmpegMissingError as exc:
        tmp.unlink(missing_ok=True)
        raise HTTPException(status_code=503, detail=str(exc))
    except ve.VideoError as exc:
        tmp.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc))

    video_id = storage.new_upload_id()
    tmp.replace(config.UPLOADS_DIR / f"{video_id}.video")
    return {"video_id": video_id, **info.to_dict()}


@router.post("/video/preview")
def preview_video(req: VideoPreviewRequest) -> Response:
    path = _video_path(req.video_id)
    info = _info(path)
    opts = req.settings.to_options()
    start = req.settings.start
    end = min(req.settings.end or info.duration, info.duration)
    try:
        pal = _cached_palette(path, info, opts, start, end, req.settings)
        out = ve.preview_frame(path, info, opts, req.time, pal, max_side=config.PREVIEW_MAX_SIDE)
    except ve.FFmpegMissingError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except (ve.VideoError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    buf = io.BytesIO()
    out.save(buf, "PNG")
    return Response(content=buf.getvalue(), media_type="image/png",
                    headers={"Cache-Control": "no-store"})


def _cached_palette(path, info, opts, start, end, settings):
    key_src = json.dumps({"v": str(path), "s": start, "e": end, "p": settings.palette,
                          "c": settings.colors, "cp": settings.custom_palette,
                          "px": settings.pixel_size, "w": settings.width, "h": settings.height,
                          "r": settings.rotate, "fh": settings.flip_h, "fv": settings.flip_v,
                          "b": settings.brightness, "ct": settings.contrast, "sa": settings.saturation},
                         sort_keys=True)
    key = hashlib.sha256(key_src.encode()).hexdigest()
    if key not in _palette_cache:
        if len(_palette_cache) >= _PALETTE_CACHE_MAX:
            _palette_cache.pop(next(iter(_palette_cache)))
        _palette_cache[key] = ve.build_palette(path, info, opts, start, end)
    return _palette_cache[key]


@router.post("/video/export")
def export_video(req: VideoExportRequest) -> dict:
    _video_path(req.video_id)
    try:
        ve.check_ffmpeg()
        job = services.submit_video_job(req.video_id, req.settings.filename or "video", req.settings)
    except ve.FFmpegMissingError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except (ve.VideoError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"job_id": job.id, "status": job.status}


@router.get("/video/download/{filename}")
def download_video(filename: str) -> FileResponse:
    path = storage.output_path_for_download(filename)
    if path is None:
        raise HTTPException(status_code=404, detail="File tidak ditemukan.")
    return FileResponse(path, filename=path.name, media_type="video/mp4")
