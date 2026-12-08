"""Presets, history, settings, maintenance, and opening the output folder."""
import os
import subprocess
import sys

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from backend.app import config, history, presets, settings_store, storage
from backend.app.jobs import jobs
from backend.app.schemas import AppSettings, PresetCreate, PresetRename

router = APIRouter(prefix="/api", tags=["library"])


def _preset_id_ok(preset_id: str) -> None:
    if not (preset_id.startswith("builtin-") or storage.is_valid_id(preset_id)):
        raise HTTPException(status_code=404, detail="Preset tidak ditemukan.")


@router.get("/presets")
def list_presets() -> dict:
    return {"presets": presets.list_presets()}


@router.post("/presets")
def create_preset(req: PresetCreate) -> dict:
    try:
        return presets.save_user_preset(req.name, req.settings)
    except presets.PresetError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.patch("/presets/{preset_id}")
def rename_preset(preset_id: str, req: PresetRename) -> dict:
    _preset_id_ok(preset_id)
    if preset_id.startswith("builtin-"):
        raise HTTPException(status_code=403, detail="Preset bawaan tidak bisa diubah.")
    try:
        result = presets.rename_user_preset(preset_id, req.name)
    except presets.PresetError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if result is None:
        raise HTTPException(status_code=404, detail="Preset tidak ditemukan.")
    return result


@router.delete("/presets/{preset_id}")
def delete_preset(preset_id: str) -> dict:
    _preset_id_ok(preset_id)
    try:
        removed = presets.delete_user_preset(preset_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    if not removed:
        raise HTTPException(status_code=404, detail="Preset tidak ditemukan.")
    return {"deleted": preset_id}


@router.get("/presets/{preset_id}/export")
def export_preset(preset_id: str):
    _preset_id_ok(preset_id)
    payload = presets.export_preset(preset_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="Preset tidak ditemukan.")
    return JSONResponse(payload, headers={
        "Content-Disposition": f'attachment; filename="{storage.sanitize_stem(payload["name"], "preset")}.json"'})


@router.post("/presets/import")
async def import_preset(file: UploadFile = File(...)) -> dict:
    raw = await file.read(config.MAX_PRESET_BYTES + 1)
    try:
        return presets.import_preset(raw)
    except presets.PresetError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/history")
def get_history(limit: int = 100) -> dict:
    return {"entries": history.list_entries(max(1, min(limit, 500)))}


@router.delete("/history")
def clear_history() -> dict:
    return {"removed": history.clear()}


@router.get("/settings")
def get_settings() -> dict:
    return settings_store.load().model_dump()


@router.put("/settings")
def put_settings(req: AppSettings) -> dict:
    if req.default_preset and presets.get_preset(req.default_preset) is None:
        raise HTTPException(status_code=400, detail="Default preset tidak ditemukan.")
    return settings_store.save(req).model_dump()


@router.post("/maintenance/clear-temp")
def clear_temp() -> dict:
    """Delete uploaded copies and temporary files. Never touches output/."""
    if jobs.has_active():
        raise HTTPException(status_code=409, detail="Tunggu job yang sedang berjalan selesai dulu.")
    removed, freed = 0, 0
    for folder in (config.UPLOADS_DIR, config.TEMP_DIR):
        if not folder.is_dir():
            continue
        for path in folder.iterdir():
            if path.is_file() and path.name != ".gitkeep":  # includes stale .part uploads
                freed += path.stat().st_size
                path.unlink()
                removed += 1
    return {"removed_files": removed, "freed_bytes": freed}


@router.post("/system/open-output")
def open_output() -> dict:
    """Open the fixed output folder in the OS file manager. No user-supplied path."""
    folder = str(config.OUTPUT_DIR)
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        if os.name == "nt":
            os.startfile(folder)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", folder])
        else:
            subprocess.Popen(["xdg-open", folder])
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Tidak bisa membuka folder: {exc}")
    return {"opened": folder}
