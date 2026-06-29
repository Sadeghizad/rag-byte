# app/models/chat.py

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ChatSession:
    chat_id: str
    user_id: Optional[str]
    doc_id: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    title: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if data.get("metadata") is None:
            data["metadata"] = {}
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChatSession":
        payload = dict(data)
        metadata = payload.get("metadata")
        if metadata is None:
            metadata = {}
        payload["metadata"] = metadata
        return cls(**payload)


@dataclass
class Message:
    message_id: str
    chat_id: str
    role: str
    content: str
    created_at: Optional[str] = None
    retrieval_snapshot: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if data.get("metadata") is None:
            data["metadata"] = {}
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        payload = dict(data)
        metadata = payload.get("metadata")
        if metadata is None:
            metadata = {}
        payload["metadata"] = metadata
        return cls(**payload)


@dataclass
class RetrievalSnapshot:
    snapshot_id: str
    chat_id: Optional[str]
    doc_id: str
    query_text: str
    query_embedding_model: Optional[str]
    top_k_chunk_ids: List[str]
    retrieval_scores: Optional[List[float]] = None
    prompt_version: Optional[str] = None
    created_at: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if data.get("metadata") is None:
            data["metadata"] = {}
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RetrievalSnapshot":
        payload = dict(data)
        metadata = payload.get("metadata")
        if metadata is None:
            metadata = {}
        payload["metadata"] = metadata
        return cls(**payload)
