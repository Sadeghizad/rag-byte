from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from werkzeug.datastructures import FileStorage


@dataclass(frozen=True)
class SavedFileInfo:
    original_filename: str
    safe_filename: str
    file_path: str
    sha256: str
    size_bytes: int


class FileService:
    """
    File storage service for uploaded text files.

    MVP assumptions:
    - Local filesystem storage
    - Text-only ingestion for now
    - Deterministic safe file naming
    """

    def __init__(self, upload_dir: str = "storage/uploads") -> None:
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def sanitize_filename(self, filename: str) -> str:
        filename = os.path.basename(filename or "").strip()
        filename = filename.replace(" ", "_")
        filename = re.sub(r"[^A-Za-z0-9_.-]+", "_", filename)
        filename = re.sub(r"_+", "_", filename).strip("._")
        return filename or "upload.txt"

    def allowed_text_file(self, filename: str) -> bool:
        ext = Path(filename).suffix.lower()
        return ext in {".txt", ".md", ".text", ".rtf"}

    def compute_sha256(self, data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    def save_uploaded_file(self, uploaded_file: FileStorage, doc_id: Optional[str] = None) -> SavedFileInfo:
        if uploaded_file is None:
            raise ValueError("uploaded_file is required.")

        original_filename = uploaded_file.filename or "upload.txt"

        if not self.allowed_text_file(original_filename):
            raise ValueError("Only text files are supported in this MVP.")

        safe_filename = self.sanitize_filename(original_filename)

        if doc_id:
            stem = Path(safe_filename).stem
            suffix = Path(safe_filename).suffix or ".txt"
            safe_filename = f"{doc_id}_{stem}{suffix}"

        file_path = self.upload_dir / safe_filename
        raw_bytes = uploaded_file.read()

        if not raw_bytes:
            raise ValueError("Uploaded file is empty.")

        sha256 = self.compute_sha256(raw_bytes)

        with file_path.open("wb") as f:
            f.write(raw_bytes)

        return SavedFileInfo(
            original_filename=original_filename,
            safe_filename=safe_filename,
            file_path=str(file_path),
            sha256=sha256,
            size_bytes=len(raw_bytes),
        )

    def read_text_file(self, file_path: str) -> str:
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        raw = path.read_bytes()

        for encoding in ("utf-8-sig", "utf-8", "cp1256", "latin-1"):
            try:
                return raw.decode(encoding)
            except UnicodeDecodeError:
                continue

        raise UnicodeDecodeError("utf-8", b"", 0, 1, "Unable to decode file with supported encodings")

    def save_normalized_text(
        self,
        normalized_text: str,
        doc_id: str,
        normalized_dir: str = "storage/normalized"
    ) -> str:
        out_dir = Path(normalized_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        path = out_dir / f"{doc_id}.normalized.txt"
        path.write_text(normalized_text, encoding="utf-8")

        return str(path)

    def save_json_artifact(self, content: str, doc_id: str, artifact_dir: str, suffix: str) -> str:
        out_dir = Path(artifact_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        path = out_dir / f"{doc_id}.{suffix}"
        path.write_text(content, encoding="utf-8")

        return str(path)

    # ------------------------------------------------------------------
    # Backward-compatible aliases for existing route code
    # ------------------------------------------------------------------

    def save_file(self, uploaded_file: FileStorage, filename: Optional[str] = None) -> str:
        """
        Compatibility wrapper used by upload_routes.py

        Current route calls:
            save_file(file, filename)

        We preserve that API and return only the saved file path.
        """
        if uploaded_file is None:
            raise ValueError("uploaded_file is required.")

        original_name = filename or uploaded_file.filename or "upload.txt"

        if not self.allowed_text_file(original_name):
            raise ValueError("Only text files are supported in this MVP.")

        safe_filename = self.sanitize_filename(original_name)
        file_path = self.upload_dir / safe_filename

        raw_bytes = uploaded_file.read()

        if not raw_bytes:
            raise ValueError("Uploaded file is empty.")

        with file_path.open("wb") as f:
            f.write(raw_bytes)

        return str(file_path)

    def read_text(self, file_path: str) -> str:
        """
        Compatibility alias for old route usage.
        """
        return self.read_text_file(file_path)

    def save_normalized(self, normalized_text: str, doc_id: str, normalized_dir: str = "storage/normalized") -> str:
        """
        Compatibility alias for old route usage.
        """
        return self.save_normalized_text(normalized_text, doc_id, normalized_dir)
