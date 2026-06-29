# app/services/prompt_service.py

from __future__ import annotations

from typing import Iterable, List

from .retrieval_service import RetrievedChunk


class PromptService:
    """
    Grounded prompt builder with strict answer policy.
    """

    VERSION = "grounded_qa_v1"

    def build_system_prompt(self) -> str:
        return (
            "You are a grounded Persian QA assistant.\n"
            "Answer only using the provided context.\n"
            "If the answer is not supported by the context, say that the answer is not present in the uploaded text.\n"
            "Do not use outside knowledge.\n"
            "Return a concise answer and include citations from the retrieved chunks."
        )

    def build_user_prompt(self, question: str, chunks: List[RetrievedChunk]) -> str:
        context_block = self._format_context(chunks)
        return (
            f"Context:\n{context_block}\n\n"
            f"Question:\n{question}\n\n"
            "Instructions:\n"
            "1) Answer only from the context.\n"
            "2) If evidence is insufficient, explicitly say so.\n"
            "3) Include citations as [chunk_id]."
        )

    def _format_context(self, chunks: List[RetrievedChunk]) -> str:
        if not chunks:
            return "No retrieved context available."

        lines = []
        for i, chunk in enumerate(chunks, start=1):
            source = chunk.metadata.get("source") or chunk.metadata.get("original_filename") or "unknown"
            chunk_index = chunk.metadata.get("chunk_index", i)
            lines.append(
                f"[{chunk.chunk_id}] source={source} chunk_index={chunk_index}\n"
                f"{chunk.text}"
            )
        return "\n\n".join(lines)
