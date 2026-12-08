"""Shared export logic for the API and batch jobs. Every export is recorded in history."""
from __future__ import annotations

from backend.app import config, history, storage
from backend.app.engine import video_engine as ve
from backend.app.engine.image_engine import load_image, process_image
from backend.app.jobs import Job, jobs
from backend.app.schemas import ImageSettings, VideoSettings

IMAGE_KIND = "image_export"
VIDEO_KIND = "video_export"


def _tracked(kind: str, name: str, fmt: str | None, run):
    """Run an export and write its outcome to history. Re-raises so the job reflects it."""
    try:
        result = run()
    except ve.CancelledError:
        history.add(kind, name, "cancelled", fmt=fmt, message="Dibatalkan.")
        raise
    except Exception as exc:
        history.add(kind, name, "failed", fmt=fmt, message=str(exc) or exc.__class__.__name__)
        raise
    history.add(kind, name, "done", fmt=fmt, filename=result.get("filename"))
    return result


def export_image_file(image_id: str, settings: ImageSettings, name: str | None) -> dict:
    """Synchronous image export. Raises LookupError (unknown id) or ValueError (bad input)."""
    path = storage.upload_path(image_id)
    if path is None:
        raise LookupError("Gambar tidak ditemukan. Upload ulang file.")
    loaded = load_image(path.read_bytes())
    out = process_image(loaded, settings.to_options())

    storage.ensure_dirs()
    stem = storage.sanitize_stem(settings.filename or name, default="pixelforge")
    target = storage.unique_output_path(stem, settings.export_format)
    if settings.export_format == "webp":
        out.save(target, "WEBP", quality=95)
    else:
        out.save(target, "PNG", optimize=True)
    return {"filename": target.name, "url": f"/api/image/download/{target.name}",
            "width": out.width, "height": out.height}


def image_export(image_id: str, settings: ImageSettings, name: str | None) -> dict:
    display = name or "gambar"
    return _tracked(IMAGE_KIND, display, settings.export_format,
                    lambda: export_image_file(image_id, settings, name))


def submit_image_job(image_id: str, name: str, settings: ImageSettings) -> Job:
    if storage.upload_path(image_id) is None:
        raise LookupError("Gambar tidak ditemukan. Upload ulang file.")
    return jobs.submit(IMAGE_KIND, lambda job: image_export(image_id, settings, name),
                       meta={"name": name})


def submit_video_job(video_id: str, name: str, settings: VideoSettings) -> Job:
    """Probe the file now (fail fast), then queue the export."""
    path = storage.video_path(video_id)
    if path is None:
        raise LookupError("Video tidak ditemukan. Upload ulang file.")
    info = ve.probe(path)
    if settings.start >= info.duration:
        raise ValueError("Waktu mulai melewati durasi video.")
    stem = storage.sanitize_stem(settings.filename or name, default="pixelforge_video")

    def run(job: Job) -> dict:
        def report(p: float) -> None:
            job.progress = p

        def export() -> dict:
            final = ve.export_video(path, info, settings, config.OUTPUT_DIR, stem,
                                    report, job.cancel_event)
            return {"filename": final.name, "url": f"/api/video/download/{final.name}"}

        return _tracked(VIDEO_KIND, name, "mp4", export)

    return jobs.submit(VIDEO_KIND, run, meta={"name": name})
