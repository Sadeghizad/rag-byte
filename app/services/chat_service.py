# app/services/chat_service.py

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import requests

from .prompt_service import PromptService
from .retrieval_service import RetrievalService, RetrievedChunk, RetrievalResult


@dataclass(frozen=True)
class ChatResult:
    answer: str
    retrieved_chunks: List[RetrievedChunk]
    prompt_version: str


class ChatService:
    """
    Chat orchestration for grounded document QA.
    """

    DEFAULT_URL = "https://api.gapgpt.app/v1/chat/completions"

    def __init__(
        self,
        retrieval_service: RetrievalService,
        prompt_service: Optional[PromptService] = None,
        api_key: str | None = None,
        chat_model: str = "gapgpt-qwen-3.6",
        chat_url: str | None = None,
        timeout: int = 120,
    ) -> None:
        self.retrieval_service = retrieval_service
        self.prompt_service = prompt_service or PromptService()
        self.api_key = api_key or os.getenv("GAPGPT_API_KEY")
        if not self.api_key:
            raise ValueError("Please set GAPGPT_API_KEY environment variable.")
        self.chat_model = chat_model
        self.chat_url = chat_url or self.DEFAULT_URL
        self.timeout = timeout

    def answer(self, question: str, doc_id: str, top_k: int = 5, history: Optional[List[Dict[str, str]]] = None) -> ChatResult:
        retrieval = self.retrieval_service.retrieve(query=question, doc_id=doc_id, top_k=top_k)
        messages = self._build_messages(question, retrieval.chunks, history or [])

        response = requests.post(
            self.chat_url,
            headers=self._headers(),
            json={
                "model": self.chat_model,
                "messages": messages,
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()

        answer = data["choices"][0]["message"]["content"]
        return ChatResult(
            answer=answer,
            retrieved_chunks=retrieval.chunks,
            prompt_version=self.prompt_service.VERSION,
        )

    def _build_messages(
        self,
        question: str,
        chunks: List[RetrievedChunk],
        history: List[Dict[str, str]],
    ) -> List[Dict[str, str]]:
        messages: List[Dict[str, str]] = [{"role": "system", "content": self.prompt_service.build_system_prompt()}]

        for item in history[-4:]:
            role = item.get("role")
            content = item.get("content")
            if role in {"user", "assistant", "system"} and content:
                messages.append({"role": role, "content": content})

        user_prompt = self.prompt_service.build_user_prompt(question, chunks)
        messages.append({"role": "user", "content": user_prompt})
        return messages

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
