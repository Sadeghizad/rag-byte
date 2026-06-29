# app/services/vector_service.py

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Sequence

import chromadb


@dataclass(frozen=True)
class VectorRecord:
    chunk_id: str
    document: str
    embedding: List[float]
    metadata: Dict[str, Any]


class VectorService:
    """
    ChromaDB persistence and retrieval wrapper.
    """

    def __init__(self, path: str = "./chroma_db", collection_name: str = "persian_docs") -> None:
        self.client = chromadb.PersistentClient(path=path)
        self.collection = self.client.get_or_create_collection(name=collection_name)

    def add_chunks(
        self,
        chunk_ids: Sequence[str],
        embeddings: Sequence[Sequence[float]],
        documents: Sequence[str],
        metadatas: Sequence[Dict[str, Any]],
    ) -> None:
        if not (len(chunk_ids) == len(embeddings) == len(documents) == len(metadatas)):
            raise ValueError("All input sequences must have the same length.")

        self.collection.add(
            ids=list(chunk_ids),
            embeddings=[list(e) for e in embeddings],
            documents=list(documents),
            metadatas=list(metadatas),
        )

    def upsert_chunks(
        self,
        chunk_ids: Sequence[str],
        embeddings: Sequence[Sequence[float]],
        documents: Sequence[str],
        metadatas: Sequence[Dict[str, Any]],
    ) -> None:
        if not (len(chunk_ids) == len(embeddings) == len(documents) == len(metadatas)):
            raise ValueError("All input sequences must have the same length.")

        try:
            self.collection.upsert(
                ids=list(chunk_ids),
                embeddings=[list(e) for e in embeddings],
                documents=list(documents),
                metadatas=list(metadatas),
            )
        except AttributeError:
            self.collection.add(
                ids=list(chunk_ids),
                embeddings=[list(e) for e in embeddings],
                documents=list(documents),
                metadatas=list(metadatas),
            )

    def query(
        self,
        query_embedding: Sequence[float],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return self.collection.query(
            query_embeddings=[list(query_embedding)],
            n_results=n_results,
            where=where,
        )

    def get_by_ids(self, ids: Sequence[str]) -> Dict[str, Any]:
        return self.collection.get(ids=list(ids), include=["documents", "metadatas", "embeddings"])

    def delete_by_doc_id(self, doc_id: str) -> None:
        try:
            self.collection.delete(where={"doc_id": doc_id})
        except Exception:
            pass
