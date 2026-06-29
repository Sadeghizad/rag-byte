# app/utils/config.py

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict


BASE_DIR = Path(__file__).resolve().parents[2]


def _env(name: str, default: str) -> str:
    value = os.getenv(name)
    return value if value not in (None, "") else default


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value in (None, ""):
        return default
    return int(value)


def _env_float(name: str, default: float) -> float:
    value = os.getenv(name)
    if value in (None, ""):
        return default
    return float(value)


@dataclass(frozen=True)
class Config:
    app_name: str = _env("APP_NAME", "rag-grounded-flask")
    flask_env: str = _env("FLASK_ENV", "development")
    secret_key: str = _env("SECRET_KEY", "dev-secret-key-change-me")

    database_path: str = _env("DATABASE_PATH", str(BASE_DIR / "instance" / "app.db"))
    upload_dir: str = _env("UPLOAD_DIR", str(BASE_DIR / "storage" / "uploads"))
    normalized_dir: str = _env("NORMALIZED_DIR", str(BASE_DIR / "storage" / "normalized"))
    chroma_path: str = _env("CHROMA_PATH", str(BASE_DIR / "vector_db"))

    gapgpt_api_key: str = _env("GAPGPT_API_KEY", "")
    embedding_url: str = _env("EMBEDDING_URL", "https://api.gapgpt.app/v1/embeddings")
    chat_url: str = _env("CHAT_URL", "https://api.gapgpt.app/v1/chat/completions")
    embedding_model: str = _env("EMBEDDING_MODEL", "text-embedding-3-large")
    chat_model: str = _env("CHAT_MODEL", "gapgpt-qwen-3.6")

    normalization_version: str = _env("NORMALIZATION_VERSION", "v1")
    chunking_version: str = _env("CHUNKING_VERSION", "para_350w_overlap50_v1")
    prompt_version: str = _env("PROMPT_VERSION", "grounded_qa_v1")
    retrieval_top_k: int = _env_int("RETRIEVAL_TOP_K", 5)
    answer_context_k: int = _env_int("ANSWER_CONTEXT_K", 3)
    chunk_target_words: int = _env_int("CHUNK_TARGET_WORDS", 350)
    chunk_overlap_words: int = _env_int("CHUNK_OVERLAP_WORDS", 50)

    request_timeout_seconds: int = _env_int("REQUEST_TIMEOUT_SECONDS", 120)
    max_upload_mb: int = _env_int("MAX_UPLOAD_MB", 20)

    allowed_extensions: str = _env("ALLOWED_EXTENSIONS", "txt")
    log_level: str = _env("LOG_LEVEL", "INFO")
    log_file: str = _env("LOG_FILE", "")

    def allowed_extension_set(self) -> set[str]:
        return {ext.strip().lower() for ext in self.allowed_extensions.split(",") if ext.strip()}

    def paths(self) -> Dict[str, str]:
        return {
            "database_path": self.database_path,
            "upload_dir": self.upload_dir,
            "normalized_dir": self.normalized_dir,
            "chroma_path": self.chroma_path,
        }
