# app/models/chunk.py

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, Optional


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    chunk_index: int
    text: str
    word_count: int
    start_word: int
    end_word: int
    chunking_version: str
    normalization_version: Optional[str] = None
    embedding_model: Optional[str] = None
    vector_id: Optional[str] = None
    created_at: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if data.get("metadata") is None:
            data["metadata"] = {}
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Chunk":
        payload = dict(data)
        metadata = payload.get("metadata")
        if metadata is None:
            metadata = {}
        payload["metadata"] = metadata
        return cls(**payload)
