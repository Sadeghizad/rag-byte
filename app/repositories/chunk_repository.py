# app/repositories/chunk_repository.py

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class ChunkRecord:
    chunk_id: str
    doc_id: str
    chunk_index: int
    text: str
    word_count: int
    start_word: int
    end_word: int
    chunking_version: str
    normalization_version: Optional[str]
    embedding_model: Optional[str]
    vector_id: Optional[str]
    metadata_json: Optional[str]
    created_at: str


class ChunkRepository:
    """
    SQLite repository for chunk metadata and indexing provenance.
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
                CREATE TABLE IF NOT EXISTS chunks (
                    chunk_id TEXT PRIMARY KEY,
                    doc_id TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    word_count INTEGER NOT NULL,
                    start_word INTEGER NOT NULL,
                    end_word INTEGER NOT NULL,
                    chunking_version TEXT NOT NULL,
                    normalization_version TEXT,
                    embedding_model TEXT,
                    vector_id TEXT,
                    metadata_json TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(doc_id) REFERENCES documents(doc_id)
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_chunks_doc_id ON chunks(doc_id)"
            )
            conn.commit()

    def create(
        self,
        chunk_id: str,
        doc_id: str,
        chunk_index: int,
        text: str,
        word_count: int,
        start_word: int,
        end_word: int,
        chunking_version: str,
        normalization_version: Optional[str] = None,
        embedding_model: Optional[str] = None,
        vector_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ChunkRecord:
        created_at = datetime.utcnow().isoformat()
        metadata_json = json.dumps(metadata, ensure_ascii=False) if metadata is not None else None

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO chunks (
                    chunk_id, doc_id, chunk_index, text, word_count,
                    start_word, end_word, chunking_version, normalization_version,
                    embedding_model, vector_id, metadata_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    chunk_id,
                    doc_id,
                    chunk_index,
                    text,
                    word_count,
                    start_word,
                    end_word,
                    chunking_version,
                    normalization_version,
                    embedding_model,
                    vector_id,
                    metadata_json,
                    created_at,
                ),
            )
            conn.commit()

        return self.get(chunk_id)

    def bulk_create(self, records: List[Dict[str, Any]]) -> None:
        if not records:
            return

        created_at = datetime.utcnow().isoformat()
        payload = []
        for record in records:
            metadata = record.get("metadata")
            metadata_json = json.dumps(metadata, ensure_ascii=False) if metadata is not None else None
            payload.append(
                (
                    record["chunk_id"],
                    record["doc_id"],
                    record["chunk_index"],
                    record["text"],
                    record["word_count"],
                    record["start_word"],
                    record["end_word"],
                    record["chunking_version"],
                    record.get("normalization_version"),
                    record.get("embedding_model"),
                    record.get("vector_id"),
                    metadata_json,
                    record.get("created_at", created_at),
                )
            )

        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO chunks (
                    chunk_id, doc_id, chunk_index, text, word_count,
                    start_word, end_word, chunking_version, normalization_version,
                    embedding_model, vector_id, metadata_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                payload,
            )
            conn.commit()

    def get(self, chunk_id: str) -> ChunkRecord:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM chunks WHERE chunk_id = ?",
                (chunk_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Chunk not found: {chunk_id}")

        return self._row_to_record(row)

    def list_by_doc(self, doc_id: str) -> List[ChunkRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM chunks WHERE doc_id = ? ORDER BY chunk_index ASC",
                (doc_id,),
            ).fetchall()

        return [self._row_to_record(row) for row in rows]


    def update_vector_info(
        self,
        chunk_id: str,
        vector_id: Optional[str] = None,
        embedding_model: Optional[str] = None,
    ) -> ChunkRecord:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE chunks
                SET vector_id = COALESCE(?, vector_id),
                    embedding_model = COALESCE(?, embedding_model)
                WHERE chunk_id = ?
                """,
                (vector_id, embedding_model, chunk_id),
            )
            conn.commit()

        return self.get(chunk_id)

    def delete_by_doc_id(self, doc_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
            conn.commit()

    def delete(self, chunk_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM chunks WHERE chunk_id = ?", (chunk_id,))
            conn.commit()

    def _row_to_record(self, row: sqlite3.Row) -> ChunkRecord:
        return ChunkRecord(
            chunk_id=row["chunk_id"],
            doc_id=row["doc_id"],
            chunk_index=row["chunk_index"],
            text=row["text"],
            word_count=row["word_count"],
            start_word=row["start_word"],
            end_word=row["end_word"],
            chunking_version=row["chunking_version"],
            normalization_version=row["normalization_version"],
            embedding_model=row["embedding_model"],
            vector_id=row["vector_id"],
            metadata_json=row["metadata_json"],
            created_at=row["created_at"],
        )
