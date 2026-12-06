"""Image Studio API: upload, preview, export, download."""
import io

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response

from backend.app import config, services, storage
from backend.app.engine.image_engine import ImageValidationError, load_image, process_image
from backend.app.engine.palettes import PALETTE_LABELS, PALETTES
from backend.app.schemas import ProcessRequest

router = APIRouter(prefix="/api/image", tags=["image"])


def _load_stored(image_id: str):
    path = storage.upload_path(image_id)
    if path is None:
        raise HTTPException(status_code=404, detail="Gambar tidak ditemukan. Upload ulang file.")
    return load_image(path.read_bytes())


@router.get("/palettes")
def list_palettes() -> dict:
    options = [{"key": "auto", "label": PALETTE_LABELS["auto"], "colors": None}]
    for key in PALETTES:
        options.append({"key": key, "label": PALETTE_LABELS.get(key, key), "colors": len(PALETTES[key])})
    return {"palettes": options}


@router.post("/upload")
async def upload_image(file: UploadFile = File(...)) -> dict:
    storage.ensure_dirs()
    tmp = config.UPLOADS_DIR / f".{storage.new_upload_id()}.part"
    try:
        size = await storage.save_upload(file, tmp, config.MAX_UPLOAD_BYTES)
    except storage.UploadTooLarge as exc:
        raise HTTPException(status_code=413, detail=str(exc))
    try:
        data = tmp.read_bytes()
        loaded = load_image(data)
    except ImageValidationError as exc:
        tmp.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc))

    image_id = storage.new_upload_id()
    tmp.replace(config.UPLOADS_DIR / f"{image_id}.img")
    return {
        "image_id": image_id,
        "width": loaded.original_size[0],
        "height": loaded.original_size[1],
        "format": loaded.format,
        "size_bytes": size,
    }


@router.post("/preview")
def preview_image(req: ProcessRequest) -> Response:
    loaded = _load_stored(req.image_id)
    try:
        out = process_image(loaded, req.settings.to_options(), max_side=config.PREVIEW_MAX_SIDE)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    buf = io.BytesIO()
    out.save(buf, "PNG")
    return Response(content=buf.getvalue(), media_type="image/png",
                    headers={"Cache-Control": "no-store"})


@router.post("/export")
def export_image(req: ProcessRequest) -> dict:
    try:
        return services.image_export(req.image_id, req.settings, req.settings.filename)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/download/{filename}")
def download_output(filename: str) -> FileResponse:
    path = storage.output_path_for_download(filename)
    if path is None:
        raise HTTPException(status_code=404, detail="File tidak ditemukan.")
    return FileResponse(path, filename=path.name)
