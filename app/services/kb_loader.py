"""
file name- kb_loader.py
Knowledge base loader and lightweight retriever for a single static text file.
"""

import os
import logging
from typing import List, Dict, Any, Optional

from ..config import settings

logger = logging.getLogger(__name__)


class KnowledgeBase:
    """Loads and serves relevant snippets from a static text file KB."""

    def __init__(self):
        self.file_path = settings.KB_FILE_PATH
        self.cached_mtime = 0.0
        self.cached_text = ""
        self.paragraphs: List[str] = []
        self.top_k = settings.TOP_K_RESULTS

    def _read_file(self) -> str:
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"Knowledge base file not found: {self.file_path}")
        with open(self.file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    def _split_paragraphs(self, text: str) -> List[str]:
        # Split on blank lines; keep non-empty trimmed paragraphs
        # Prefer double-newline, but also split long paragraphs into ~500-800 char chunks
        parts = [p.strip() for p in text.split("\n\n")]
        normalized: List[str] = []
        for p in parts:
            if len(p) <= 800:
                if p:
                    normalized.append(p)
                continue
            start = 0
            step = 700
            while start < len(p):
                normalized.append(p[start:start+800])
                start += step
        if not normalized:
            normalized = parts
        parts = [p for p in normalized if p]
        return [p for p in parts if p]

    def _maybe_reload(self):
        try:
            mtime = os.path.getmtime(self.file_path)
        except FileNotFoundError:
            raise
        if mtime != self.cached_mtime:
            text = self._read_file()
            self.cached_text = text
            self.paragraphs = self._split_paragraphs(text)
            self.cached_mtime = mtime
            logger.info(f"Knowledge base loaded: {len(self.paragraphs)} paragraphs from {self.file_path}")

    def _score(self, query: str, paragraph: str) -> float:
        # Simple keyword overlap score with basic normalization
        q_tokens = {t.lower().strip('.,:;!?()[]"\'') for t in query.split() if t.isascii()}
        if not q_tokens:
            return 0.0
        p_tokens = {t.lower().strip('.,:;!?()[]"\'') for t in paragraph.split() if t.isascii()}
        overlap = len(q_tokens & p_tokens)
        density = overlap / (len(q_tokens) or 1)
        length_penalty = min(1.0, 500 / max(50, len(paragraph)))
        return density * 0.9 + length_penalty * 0.1

    def retrieve(self, query: str) -> List[Dict[str, Any]]:
        self._maybe_reload()
        if not self.paragraphs:
            return []
        scored = [
            {"content": p, "score": self._score(query, p), "chunk_index": i}
            for i, p in enumerate(self.paragraphs)
        ]
        scored.sort(key=lambda x: x["score"], reverse=True)
        return [s for s in scored[: self.top_k] if s["score"] > 0]

    def direct_answer(self, query: str) -> Optional[str]:
        """Heuristics to extract direct facts like website, email, phone from KB.

        This prefers exact facts from the file and bypasses the model when found.
        """
        self._maybe_reload()
        q = query.lower()
        text = self.cached_text
        if not text:
            return None

        import re

        def _clean(val: str) -> str:
            return val.strip().strip(".,);]\n\r ")

        # WEBSITE extraction
        if "website" in q or "url" in q or "site" in q:
            for line in text.splitlines():
                if "website" in line.lower():
                    m = re.search(r"(https?://[^\s)]+|www\.[^\s)]+|[A-Za-z0-9.-]+\.[A-Za-z]{2,}[^\s)]*)", line)
                    if m:
                        candidate = m.group(1)
                        if "@" not in candidate:
                            return _clean(candidate)
                    parts = line.split(":", 1)
                    if len(parts) == 2:
                        token = parts[1].strip()
                        if token and "@" not in token:
                            return _clean(token)

            m = re.search(r"https?://[^\s)]+", text)
            if m:
                return _clean(m.group(0))
            m = re.search(r"\bwww\.[^\s)]+", text)
            if m:
                return _clean(m.group(0))
            m = re.search(r"\b(?!\S+@)[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?:/[^\s)]*)?\b", text)
            if m:
                return _clean(m.group(0))
        # email
        if "email" in q or "contact" in q:
            import re
            m = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
            if m:
                return _clean(m.group(0))
        # phone
        if "phone" in q or "contact number" in q or "call" in q:
            import re
            m = re.search(r"\+?\d[\d\s().-]{6,}\d", text)
            if m:
                return _clean(m.group(0))
        return None


