"""Local secure resume storage with checksum, format validation, and text preview extraction."""
from __future__ import annotations

import hashlib
import mimetypes
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..config import RESUME_DIR, ensure_directories
from ..database import get_conn, row_to_dict, utc_now
from .validators import validate_resume_upload


def _extract_pdf_preview(path: Path, max_chars: int = 2000) -> str:
    if path.suffix.lower() != ".pdf":
        return ""
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        chunks: List[str] = []
        for page in reader.pages[:4]:
            text = page.extract_text() or ""
            if text:
                chunks.append(text.strip())
            if sum(len(c) for c in chunks) >= max_chars:
                break
        return "\n".join(chunks)[:max_chars]
    except Exception:
        return ""


def save_resume_file(original_filename: str, content: bytes, content_type: Optional[str] = None) -> Dict[str, Any]:
    ensure_directories()
    safe_orig = Path(original_filename).name  # strip any directory traversal components
    err = validate_resume_upload(safe_orig, len(content))
    if err:
        raise ValueError(err)

    ext = Path(safe_orig).suffix.lower()
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    dest = (RESUME_DIR / stored_filename).resolve()
    if RESUME_DIR.resolve() not in dest.parents:
        raise ValueError("Invalid resume storage path")

    dest.write_bytes(content)
    sha256 = hashlib.sha256(content).hexdigest()
    ctype = content_type or mimetypes.guess_type(safe_orig)[0] or "application/octet-stream"
    preview = _extract_pdf_preview(dest)
    now = utc_now()

    with get_conn() as conn:
        has_active = conn.execute("SELECT id FROM resumes WHERE is_active = 1").fetchone()
        is_active = 0 if has_active else 1
        cur = conn.execute(
            """
            INSERT INTO resumes (
                original_filename, stored_filename, content_type, extension,
                size_bytes, sha256, is_active, parsed_text_preview, uploaded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (safe_orig, stored_filename, ctype, ext, len(content), sha256, is_active, preview, now),
        )
        row = conn.execute("SELECT * FROM resumes WHERE id = ?", (cur.lastrowid,)).fetchone()
        return row_to_dict(row) or {}


def list_resumes() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM resumes ORDER BY is_active DESC, uploaded_at DESC").fetchall()
        return [dict(r) for r in rows]


def get_resume(resume_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        if resume_id is not None:
            row = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
        else:
            row = conn.execute("SELECT * FROM resumes WHERE is_active = 1 ORDER BY uploaded_at DESC LIMIT 1").fetchone()
        return row_to_dict(row)


def get_resume_disk_path(resume: Dict[str, Any]) -> Path:
    dest = (RESUME_DIR / Path(resume["stored_filename"]).name).resolve()
    if RESUME_DIR.resolve() not in dest.parents:
        raise ValueError("Invalid stored resume path")
    return dest


def set_active_resume(resume_id: int) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        target = conn.execute("SELECT id FROM resumes WHERE id = ?", (resume_id,)).fetchone()
        if not target:
            return None
        conn.execute("UPDATE resumes SET is_active = 0")
        conn.execute("UPDATE resumes SET is_active = 1 WHERE id = ?", (resume_id,))
        row = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
        return row_to_dict(row)


def delete_resume(resume_id: int) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
        if not row:
            return False
        stored = row["stored_filename"]
        was_active = bool(row["is_active"])
        conn.execute("UPDATE applications SET resume_id = NULL WHERE resume_id = ?", (resume_id,))
        conn.execute("DELETE FROM resumes WHERE id = ?", (resume_id,))
        if was_active:
            nxt = conn.execute("SELECT id FROM resumes ORDER BY uploaded_at DESC LIMIT 1").fetchone()
            if nxt:
                conn.execute("UPDATE resumes SET is_active = 1 WHERE id = ?", (nxt["id"],))
    disk = (RESUME_DIR / Path(stored).name).resolve()
    if disk.exists() and RESUME_DIR.resolve() in disk.parents:
        disk.unlink()
    return True
