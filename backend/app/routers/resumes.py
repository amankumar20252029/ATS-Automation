"""Resume Manager routes (upload, activate, preview, download, delete)."""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from ..services.resume_storage import (
    delete_resume,
    get_resume,
    get_resume_disk_path,
    list_resumes,
    save_resume_file,
    set_active_resume,
)

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


@router.get("")
def get_all_resumes() -> Dict[str, Any]:
    return {"items": list_resumes()}


@router.post("/upload")
async def upload_resume(file: UploadFile = File(...)) -> Dict[str, Any]:
    content = await file.read()
    try:
        saved = save_resume_file(file.filename or "resume.pdf", content, file.content_type)
        return saved
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{resume_id}/activate")
def activate_resume(resume_id: int) -> Dict[str, Any]:
    updated = set_active_resume(resume_id)
    if not updated:
        raise HTTPException(status_code=404, detail="Resume not found")
    return updated


@router.get("/{resume_id}/download")
def download_resume(resume_id: int) -> FileResponse:
    res = get_resume(resume_id)
    if not res:
        raise HTTPException(status_code=404, detail="Resume not found")
    path = get_resume_disk_path(res)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Resume file missing from storage")
    return FileResponse(str(path), filename=res["original_filename"], media_type=res["content_type"])


@router.delete("/{resume_id}")
def remove_resume(resume_id: int) -> Dict[str, Any]:
    ok = delete_resume(resume_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Resume not found")
    return {"deleted": True, "id": resume_id}
