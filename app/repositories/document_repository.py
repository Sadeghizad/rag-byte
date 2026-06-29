# app/repositories/document_repository.py

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class DocumentRecord:
    doc_id: str
    user_id: Optional[str]
    original_filename: str
    stored_path: str
    normalized_path: Optional[str]
    status: str
    created_at: str
    updated_at: str
    normalization_version: Optional[str]
    chunking_version: Optional[str]
    embedding_model: Optional[str]
    embedding_status: Optional[str]
    file_sha256: Optional[str]
    file_size_bytes: Optional[int]
    metadata_json: Optional[str] = None


class DocumentRepository:
    """
    SQLite repository for document metadata.
    """

    def __init__(self, db_path: str = "instance/app.db") -> None:
        self.db_path = db_path
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    user_id TEXT,
                    original_filename TEXT NOT NULL,
                    stored_path TEXT NOT NULL,
                    normalized_path TEXT,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    normalization_version TEXT,
                    chunking_version TEXT,
                    embedding_model TEXT,
                    embedding_status TEXT,
                    file_sha256 TEXT,
                    file_size_bytes INTEGER,
                    metadata_json TEXT
                )
                """
            )
            conn.commit()

    def create(
        self,
        doc_id: str,
        original_filename: str,
        stored_path: str,
        user_id: Optional[str] = None,
        normalized_path: Optional[str] = None,
        status: str = "UPLOADED",
        normalization_version: Optional[str] = None,
        chunking_version: Optional[str] = None,
        embedding_model: Optional[str] = None,
        embedding_status: Optional[str] = None,
        file_sha256: Optional[str] = None,
        file_size_bytes: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> DocumentRecord:
        now = datetime.utcnow().isoformat()
        metadata_json = json.dumps(metadata, ensure_ascii=False) if metadata is not None else None

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO documents (
                    doc_id, user_id, original_filename, stored_path, normalized_path,
                    status, created_at, updated_at, normalization_version, chunking_version,
                    embedding_model, embedding_status, file_sha256, file_size_bytes, metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc_id,
                    user_id,
                    original_filename,
                    stored_path,
                    normalized_path,
                    status,
                    now,
                    now,
                    normalization_version,
                    chunking_version,
                    embedding_model,
                    embedding_status,
                    file_sha256,
                    file_size_bytes,
                    metadata_json,
                ),
            )
            conn.commit()

        return self.get(doc_id)

    def get(self, doc_id: str) -> DocumentRecord:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM documents WHERE doc_id = ?",
                (doc_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Document not found: {doc_id}")

        return self._row_to_record(row)

    def list_all(self, user_id: Optional[str] = None) -> List[DocumentRecord]:
        with self._connect() as conn:
            if user_id is None:
                rows = conn.execute("SELECT * FROM documents ORDER BY created_at DESC").fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM documents WHERE user_id = ? ORDER BY created_at DESC",
                    (user_id,),
                ).fetchall()

        return [self._row_to_record(row) for row in rows]

    def update_status(self, doc_id: str, status: str, embedding_status: Optional[str] = None) -> DocumentRecord:
        now = datetime.utcnow().isoformat()
        with self._connect() as conn:
            if embedding_status is None:
                conn.execute(
                    """
                    UPDATE documents
                    SET status = ?, updated_at = ?
                    WHERE doc_id = ?
                    """,
                    (status, now, doc_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE documents
                    SET status = ?, embedding_status = ?, updated_at = ?
                    WHERE doc_id = ?
                    """,
                    (status, embedding_status, now, doc_id),
                )
            conn.commit()

        return self.get(doc_id)

    def update_processing_artifacts(
        self,
        doc_id: str,
        normalized_path: Optional[str] = None,
        normalization_version: Optional[str] = None,
        chunking_version: Optional[str] = None,
        embedding_model: Optional[str] = None,
        embedding_status: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> DocumentRecord:
        current = self.get(doc_id)
        now = datetime.utcnow().isoformat()

        metadata_json = current.metadata_json
        if metadata is not None:
            metadata_json = json.dumps(metadata, ensure_ascii=False)

        with self._connect() as conn:
            conn.execute(
                """
                UPDATE documents
                SET normalized_path = COALESCE(?, normalized_path),
                    normalization_version = COALESCE(?, normalization_version),
                    chunking_version = COALESCE(?, chunking_version),
                    embedding_model = COALESCE(?, embedding_model),
                    embedding_status = COALESCE(?, embedding_status),
                    metadata_json = COALESCE(?, metadata_json),
                    updated_at = ?
                WHERE doc_id = ?
                """,
                (
                    normalized_path,
                    normalization_version,
                    chunking_version,
                    embedding_model,
                    embedding_status,
                    metadata_json,
                    now,
                    doc_id,
                ),
            )
            conn.commit()

        return self.get(doc_id)

    def delete(self, doc_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))
            conn.commit()

    def _row_to_record(self, row: sqlite3.Row) -> DocumentRecord:
        return DocumentRecord(
            doc_id=row["doc_id"],
            user_id=row["user_id"],
            original_filename=row["original_filename"],
            stored_path=row["stored_path"],
            normalized_path=row["normalized_path"],
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            normalization_version=row["normalization_version"],
            chunking_version=row["chunking_version"],
            embedding_model=row["embedding_model"],
            embedding_status=row["embedding_status"],
            file_sha256=row["file_sha256"],
            file_size_bytes=row["file_size_bytes"],
            metadata_json=row["metadata_json"],
        )
