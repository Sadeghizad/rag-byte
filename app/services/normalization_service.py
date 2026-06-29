# app/services/normalization_service.py

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class NormalizationResult:
    text: str
    version: str


class NormalizationService:
    """
    Deterministic normalization for Persian/Arabic text.

    Versioning is explicit because normalization changes affect chunking,
    embeddings, retrieval, and answer reproducibility.
    """

    VERSION = "v1"

    def normalize(self, text: str) -> NormalizationResult:
        if text is None:
            raise ValueError("text is required.")

        text = unicodedata.normalize("NFKC", text)
        text = self._standardize_arabic_persian_chars(text)
        text = self._remove_control_chars(text)
        text = self._normalize_whitespace(text)
        return NormalizationResult(text=text.strip(), version=self.VERSION)

    def _standardize_arabic_persian_chars(self, text: str) -> str:
        replacements = {
            "ي": "ی",
            "ك": "ک",
            "ة": "ه",
            "ؤ": "و",
            "إ": "ا",
            "أ": "ا",
            "ٱ": "ا",
        }
        for src, dst in replacements.items():
            text = text.replace(src, dst)

        text = text.replace("\u200c", "\u200c")
        return text

    def _remove_control_chars(self, text: str) -> str:
        return "".join(ch for ch in text if ch == "\n" or ch == "\t" or unicodedata.category(ch)[0] != "C")

    def _normalize_whitespace(self, text: str) -> str:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text
