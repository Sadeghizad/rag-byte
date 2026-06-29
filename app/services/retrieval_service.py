# app/services/retrieval_service.py

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .embedding_service import EmbeddingService
from .vector_service import VectorService


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    text: str
    metadata: Dict[str, Any]
    score: float | None = None


@dataclass(frozen=True)
class RetrievalResult:
    query: str
    doc_id: str
    chunks: List[RetrievedChunk]


class RetrievalService:
    """
    Query-time retrieval with doc-level filtering.
    """

    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_service: VectorService,
    ) -> None:
        self.embedding_service = embedding_service
        self.vector_service = vector_service

    def retrieve(self, query: str, doc_id: str, top_k: int = 5) -> RetrievalResult:
        if not query:
            raise ValueError("query is required.")
        if not doc_id:
            raise ValueError("doc_id is required.")

        query_embedding = self.embedding_service.embed_text(query)
        results = self.vector_service.query(
            query_embedding=query_embedding,
            n_results=top_k,
            where={"doc_id": doc_id},
        )

        chunks: List[RetrievedChunk] = []
        ids_list = results.get("ids", [[]])[0] if results.get("ids") else []
        docs_list = results.get("documents", [[]])[0] if results.get("documents") else []
        metas_list = results.get("metadatas", [[]])[0] if results.get("metadatas") else []
        distances_list = results.get("distances", [[]])[0] if results.get("distances") else []

        for idx, chunk_id in enumerate(ids_list):
            text = docs_list[idx] if idx < len(docs_list) else ""
            meta = metas_list[idx] if idx < len(metas_list) else {}
            score = distances_list[idx] if idx < len(distances_list) else None
            chunks.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    text=text,
                    metadata=meta,
                    score=score,
                )
            )

        return RetrievalResult(query=query, doc_id=doc_id, chunks=chunks)
