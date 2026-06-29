# app/utils/hashing.py

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Union


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str, encoding: str = "utf-8") -> str:
    return sha256_bytes(text.encode(encoding))


def sha256_file(path: Union[str, Path], chunk_size: int = 1024 * 1024) -> str:
    file_path = Path(path)
    hasher = hashlib.sha256()

    with file_path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            hasher.update(chunk)

    return hasher.hexdigest()


def stable_id(*parts: object, separator: str = "|") -> str:
    payload = separator.join("" if part is None else str(part) for part in parts)
    return sha256_text(payload)
