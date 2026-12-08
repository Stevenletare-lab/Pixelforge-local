"""Job status, cancellation, retry, and batch submission."""
from fastapi import APIRouter, HTTPException

from backend.app import services, storage
from backend.app.engine import video_engine as ve
from backend.app.jobs import jobs
from backend.app.schemas import BatchImageRequest, BatchVideoRequest

router = APIRouter(prefix="/api", tags=["jobs"])


@router.get("/jobs")
def list_jobs(limit: int = 50) -> dict:
    limit = max(1, min(limit, 200))
    return {"jobs": [j.public() for j in jobs.list_recent(limit)]}


@router.get("/jobs/{job_id}")
def job_status(job_id: str) -> dict:
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job tidak ditemukan.")
    return job.public()


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> dict:
    job = jobs.cancel(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job tidak ditemukan.")
    return job.public()


@router.post("/jobs/{job_id}/retry")
def retry_job(job_id: str) -> dict:
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job tidak ditemukan.")
    new_job = jobs.retry(job_id)
    if new_job is None:
        raise HTTPException(status_code=409, detail="Job ini belum bisa diulang (masih berjalan atau berhasil).")
    return new_job.public()


@router.post("/batch/images")
def batch_images(req: BatchImageRequest) -> dict:
    out = []
    for item in req.items:
        name = item.name or "gambar"
        if not storage.is_valid_id(item.id) or storage.upload_path(item.id) is None:
            out.append({"name": name, "job_id": None, "error": "Gambar tidak ditemukan. Upload ulang."})
            continue
        job = services.submit_image_job(item.id, name, req.settings)
        out.append(job.public())
    return {"jobs": out}


@router.post("/batch/videos")
def batch_videos(req: BatchVideoRequest) -> dict:
    try:
        ve.check_ffmpeg()
    except ve.FFmpegMissingError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    out = []
    for item in req.items:
        name = item.name or "video"
        try:
            job = services.submit_video_job(item.id, name, req.settings)
            out.append(job.public())
        except (LookupError, ve.VideoError, ValueError) as exc:
            out.append({"name": name, "job_id": None, "error": str(exc)})
    return {"jobs": out}
