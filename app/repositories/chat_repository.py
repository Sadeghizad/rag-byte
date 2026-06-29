# app/repositories/chat_repository.py

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

@dataclass
class ChatSessionRecord:
    chat_id: str
    user_id: Optional[str]
    doc_id: str
    created_at: str
    updated_at: str
    title: Optional[str]
    metadata_json: Optional[str]


@dataclass
class MessageRecord:
    message_id: str
    chat_id: str
    role: str
    content: str
    created_at: str
    retrieval_snapshot_json: Optional[str]
    metadata_json: Optional[str]


class ChatRepository:
    """
    SQLite repository for chat sessions, messages, and retrieval snapshots.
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
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    chat_id TEXT PRIMARY KEY,
                    user_id TEXT,
                    doc_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    title TEXT,
                    metadata_json TEXT,
                    FOREIGN KEY(doc_id) REFERENCES documents(doc_id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_messages (
                    message_id TEXT PRIMARY KEY,
                    chat_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    retrieval_snapshot_json TEXT,
                    metadata_json TEXT,
                    FOREIGN KEY(chat_id) REFERENCES chat_sessions(chat_id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS retrieval_snapshots (
                    snapshot_id TEXT PRIMARY KEY,
                    chat_id TEXT,
                    doc_id TEXT NOT NULL,
                    query_text TEXT NOT NULL,
                    query_embedding_model TEXT,
                    top_k_chunk_ids TEXT,
                    retrieval_scores TEXT,
                    prompt_version TEXT,
                    created_at TEXT NOT NULL,
                    metadata_json TEXT,
                    FOREIGN KEY(chat_id) REFERENCES chat_sessions(chat_id),
                    FOREIGN KEY(doc_id) REFERENCES documents(doc_id)
                )
                """
            )
            conn.commit()

    def create_session(
        self,
        chat_id: str,
        doc_id: str,
        user_id: Optional[str] = None,
        title: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ChatSessionRecord:
        now = datetime.utcnow().isoformat()
        metadata_json = json.dumps(metadata, ensure_ascii=False) if metadata is not None else None

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO chat_sessions (
                    chat_id, user_id, doc_id, created_at, updated_at, title, metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (chat_id, user_id, doc_id, now, now, title, metadata_json),
            )
            conn.commit()

        return self.get_session(chat_id)

    def get_session(self, chat_id: str) -> ChatSessionRecord:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM chat_sessions WHERE chat_id = ?",
                (chat_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Chat session not found: {chat_id}")

        return self._row_to_session(row)

    def list_sessions(self, doc_id: Optional[str] = None, user_id: Optional[str] = None) -> List[ChatSessionRecord]:
        query = "SELECT * FROM chat_sessions"
        clauses = []
        params: List[Any] = []

        if doc_id is not None:
            clauses.append("doc_id = ?")
            params.append(doc_id)
        if user_id is not None:
            clauses.append("user_id = ?")
            params.append(user_id)

        if clauses:
            query += " WHERE " + " AND ".join(clauses)

        query += " ORDER BY updated_at DESC"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        return [self._row_to_session(row) for row in rows]

    def touch_session(self, chat_id: str) -> ChatSessionRecord:
        now = datetime.utcnow().isoformat()
        with self._connect() as conn:
            conn.execute(
                "UPDATE chat_sessions SET updated_at = ? WHERE chat_id = ?",
                (now, chat_id),
            )
            conn.commit()

        return self.get_session(chat_id)

    def delete_session(self, chat_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM chat_messages WHERE chat_id = ?", (chat_id,))
            conn.execute("DELETE FROM retrieval_snapshots WHERE chat_id = ?", (chat_id,))
            conn.execute("DELETE FROM chat_sessions WHERE chat_id = ?", (chat_id,))
            conn.commit()

    def add_message(
        self,
        message_id: str,
        chat_id: str,
        role: str,
        content: str,
        retrieval_snapshot: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> MessageRecord:
        created_at = datetime.utcnow().isoformat()
        retrieval_snapshot_json = json.dumps(retrieval_snapshot, ensure_ascii=False) if retrieval_snapshot is not None else None
        metadata_json = json.dumps(metadata, ensure_ascii=False) if metadata is not None else None

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO chat_messages (
                    message_id, chat_id, role, content, created_at,
                    retrieval_snapshot_json, metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message_id,
                    chat_id,
                    role,
                    content,
                    created_at,
                    retrieval_snapshot_json,
                    metadata_json,
                ),
            )
            conn.execute(
                "UPDATE chat_sessions SET updated_at = ? WHERE chat_id = ?",
                (created_at, chat_id),
            )
            conn.commit()

        return self.get_message(message_id)

    def get_message(self, message_id: str) -> MessageRecord:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM chat_messages WHERE message_id = ?",
                (message_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Message not found: {message_id}")

        return self._row_to_message(row)

    def list_messages(self, chat_id: str) -> List[MessageRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM chat_messages WHERE chat_id = ? ORDER BY created_at ASC",
                (chat_id,),
            ).fetchall()

        return [self._row_to_message(row) for row in rows]

    def add_retrieval_snapshot(
        self,
        snapshot_id: str,
        doc_id: str,
        query_text: str,
        query_embedding_model: Optional[str],
        top_k_chunk_ids: List[str],
        retrieval_scores: Optional[List[float]],
        prompt_version: Optional[str],
        chat_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        created_at = datetime.utcnow().isoformat()
        metadata_json = json.dumps(metadata, ensure_ascii=False) if metadata is not None else None
        top_k_chunk_ids_json = json.dumps(top_k_chunk_ids, ensure_ascii=False)
        retrieval_scores_json = json.dumps(retrieval_scores, ensure_ascii=False) if retrieval_scores is not None else None

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO retrieval_snapshots (
                    snapshot_id, chat_id, doc_id, query_text, query_embedding_model,
                    top_k_chunk_ids, retrieval_scores, prompt_version, created_at, metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    snapshot_id,
                    chat_id,
                    doc_id,
                    query_text,
                    query_embedding_model,
                    top_k_chunk_ids_json,
                    retrieval_scores_json,
                    prompt_version,
                    created_at,
                    metadata_json,
                ),
            )
            conn.commit()

        return self.get_retrieval_snapshot(snapshot_id)

    def get_retrieval_snapshot(self, snapshot_id: str) -> Dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM retrieval_snapshots WHERE snapshot_id = ?",
                (snapshot_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Retrieval snapshot not found: {snapshot_id}")

        return {
            "snapshot_id": row["snapshot_id"],
            "chat_id": row["chat_id"],
            "doc_id": row["doc_id"],
            "query_text": row["query_text"],
            "query_embedding_model": row["query_embedding_model"],
            "top_k_chunk_ids": json.loads(row["top_k_chunk_ids"]) if row["top_k_chunk_ids"] else [],
            "retrieval_scores": json.loads(row["retrieval_scores"]) if row["retrieval_scores"] else None,
            "prompt_version": row["prompt_version"],
            "created_at": row["created_at"],
            "metadata_json": row["metadata_json"],
        }

    def list_retrieval_snapshots(self, doc_id: Optional[str] = None, chat_id: Optional[str] = None) -> List[Dict[str, Any]]:
        query = "SELECT * FROM retrieval_snapshots"
        clauses = []
        params: List[Any] = []

        if doc_id is not None:
            clauses.append("doc_id = ?")
            params.append(doc_id)
        if chat_id is not None:
            clauses.append("chat_id = ?")
            params.append(chat_id)

        if clauses:
            query += " WHERE " + " AND ".join(clauses)

        query += " ORDER BY created_at DESC"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        snapshots: List[Dict[str, Any]] = []
        for row in rows:
            snapshots.append(
                {
                    "snapshot_id": row["snapshot_id"],
                    "chat_id": row["chat_id"],
                    "doc_id": row["doc_id"],
                    "query_text": row["query_text"],
                    "query_embedding_model": row["query_embedding_model"],
                    "top_k_chunk_ids": json.loads(row["top_k_chunk_ids"]) if row["top_k_chunk_ids"] else [],
                    "retrieval_scores": json.loads(row["retrieval_scores"]) if row["retrieval_scores"] else None,
                    "prompt_version": row["prompt_version"],
                    "created_at": row["created_at"],
                    "metadata_json": row["metadata_json"],
                }
            )
        return snapshots

    def _row_to_session(self, row: sqlite3.Row) -> ChatSessionRecord:
        return ChatSessionRecord(
            chat_id=row["chat_id"],
            user_id=row["user_id"],
            doc_id=row["doc_id"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            title=row["title"],
            metadata_json=row["metadata_json"],
        )

    def _row_to_message(self, row: sqlite3.Row) -> MessageRecord:
        return MessageRecord(
            message_id=row["message_id"],
            chat_id=row["chat_id"],
            role=row["role"],
            content=row["content"],
            created_at=row["created_at"],
            retrieval_snapshot_json=row["retrieval_snapshot_json"],
            metadata_json=row["metadata_json"],
        )

    def get_or_create_session(self, doc_id: str, user_id: Optional[str] = None) -> ChatSessionRecord:
        sessions = self.list_sessions(doc_id=doc_id, user_id=user_id)
        if sessions:
            return sessions[0]
        chat_id = str(uuid.uuid4())
        return self.create_session(chat_id=chat_id, doc_id=doc_id, user_id=user_id, title="New Chat")
    def save_message(
        self,
        chat_id: str,
        role: str,
        content: str,
        retrieval_snapshot: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> MessageRecord:
        message_id = str(uuid.uuid4())
        return self.add_message(
            message_id=message_id,
            chat_id=chat_id,
            role=role,
            content=content,
            retrieval_snapshot=retrieval_snapshot,
            metadata=metadata
        )