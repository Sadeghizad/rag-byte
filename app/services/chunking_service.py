# app/services/chunking_service.py

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    chunk_index: int
    text: str
    word_count: int
    start_word: int
    end_word: int
    chunking_version: str


@dataclass(frozen=True)
class ChunkingResult:
    chunks: List[Chunk]
    version: str


class ChunkingService:
    """
    Deterministic paragraph-aware chunker.

    Default policy:
    - target 350 words
    - overlap 50 words
    - preserve paragraph boundaries when possible
    """

    VERSION = "para_350w_overlap50_v1"

    def __init__(self, target_words: int = 350, overlap_words: int = 50) -> None:
        if target_words <= 0:
            raise ValueError("target_words must be positive.")
        if overlap_words < 0:
            raise ValueError("overlap_words cannot be negative.")
        if overlap_words >= target_words:
            raise ValueError("overlap_words must be smaller than target_words.")

        self.target_words = target_words
        self.overlap_words = overlap_words

    def chunk_text(self, text: str, doc_id: str) -> ChunkingResult:
        if text is None:
            raise ValueError("text is required.")
        if not doc_id:
            raise ValueError("doc_id is required.")

        paragraphs = self._split_paragraphs(text)
        chunks: List[Chunk] = []
        buffer_words: List[str] = []
        buffer_start_word = 0
        global_word_index = 0
        chunk_index = 0

        for para in paragraphs:
            para_words = self._words(para)
            if not para_words:
                continue

            if len(buffer_words) + len(para_words) <= self.target_words:
                if not buffer_words:
                    buffer_start_word = global_word_index
                buffer_words.extend(para_words)
                global_word_index += len(para_words)
                continue

            if buffer_words:
                chunks.append(self._make_chunk(doc_id, chunk_index, buffer_words, buffer_start_word))
                chunk_index += 1
                buffer_words = self._overlap_tail(buffer_words)
                buffer_start_word = max(0, global_word_index - len(buffer_words))

            while len(para_words) > self.target_words:
                window = para_words[: self.target_words]
                chunks.append(self._make_chunk(doc_id, chunk_index, window, global_word_index))
                chunk_index += 1

                advance = self.target_words - self.overlap_words
                para_words = para_words[advance:]
                global_word_index += advance

            if para_words:
                if not buffer_words:
                    buffer_start_word = global_word_index
                buffer_words.extend(para_words)
                global_word_index += len(para_words)

        if buffer_words:
            chunks.append(self._make_chunk(doc_id, chunk_index, buffer_words, buffer_start_word))

        return ChunkingResult(chunks=chunks, version=self.VERSION)

    def _split_paragraphs(self, text: str) -> List[str]:
        parts = re.split(r"\n\s*\n+", text.strip())
        return [p.strip() for p in parts if p.strip()]

    def _words(self, text: str) -> List[str]:
        return [w for w in re.split(r"\s+", text.strip()) if w]

    def _overlap_tail(self, words: List[str]) -> List[str]:
        if self.overlap_words == 0:
            return []
        return words[-self.overlap_words :]

    def _make_chunk(self, doc_id: str, chunk_index: int, words: List[str], start_word: int) -> Chunk:
        chunk_text = " ".join(words).strip()
        end_word = start_word + len(words) - 1
        chunk_id = self._stable_chunk_id(doc_id, chunk_index, chunk_text)
        return Chunk(
            chunk_id=chunk_id,
            doc_id=doc_id,
            chunk_index=chunk_index,
            text=chunk_text,
            word_count=len(words),
            start_word=start_word,
            end_word=end_word,
            chunking_version=self.VERSION,
        )

    def _stable_chunk_id(self, doc_id: str, chunk_index: int, chunk_text: str) -> str:
        digest = hashlib.sha256(f"{doc_id}:{chunk_index}:{chunk_text}".encode("utf-8")).hexdigest()[:16]
        return f"{doc_id}_chunk_{chunk_index}_{digest}"
