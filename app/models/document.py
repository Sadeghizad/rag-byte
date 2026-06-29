# app/models/document.py

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, Optional


@dataclass
class Document:
    doc_id: str
    user_id: Optional[str]
    original_filename: str
    stored_path: str
    normalized_path: Optional[str] = None
    status: str = "UPLOADED"
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    normalization_version: Optional[str] = None
    chunking_version: Optional[str] = None
    embedding_model: Optional[str] = None
    embedding_status: Optional[str] = None
    file_sha256: Optional[str] = None
    file_size_bytes: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if data.get("metadata") is None:
            data["metadata"] = {}
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Document":
        payload = dict(data)
        metadata = payload.get("metadata")
        if metadata is None:
            metadata = {}
        payload["metadata"] = metadata
        return cls(**payload)
