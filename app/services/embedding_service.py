# app/services/embedding_service.py

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Iterable, List, Sequence

import requests


@dataclass(frozen=True)
class EmbeddingResult:
    model: str
    embeddings: List[List[float]]


class EmbeddingService:
    """
    GAPGPT embeddings API client.
    """

    DEFAULT_URL = "https://api.gapgpt.app/v1/embeddings"

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str = "text-embedding-3-large",
        embedding_url: str | None = None,
        timeout: int = 120,
    ) -> None:
        self.api_key = api_key or os.getenv("GAPGPT_API_KEY")
        if not self.api_key:
            raise ValueError("Please set GAPGPT_API_KEY environment variable.")
        self.model_name = model_name
        self.embedding_url = embedding_url or self.DEFAULT_URL
        self.timeout = timeout

    def embed_text(self, text: str) -> List[float]:
        result = self.embed_texts([text])
        return result.embeddings[0]

    def embed_texts(self, texts: Sequence[str]) -> EmbeddingResult:
        if not texts:
            raise ValueError("texts cannot be empty.")

        payload = {
            "model": self.model_name,
            "input": list(texts),
        }

        response = requests.post(
            self.embedding_url,
            headers=self._headers(),
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()

        embeddings = [item["embedding"] for item in data["data"]]
        return EmbeddingResult(model=self.model_name, embeddings=embeddings)

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
