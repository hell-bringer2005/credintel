"""Lightweight, page-aware RAG for uploaded credit-card policies.

Uses TF-IDF retrieval instead of a heavyweight embedding service so the demo can
run comfortably on free/low-memory hosting. Gemini is used only for generation;
retrieved page chunks are the source of truth.
"""
from __future__ import annotations

import json
import os
import base64
import hashlib
from cryptography.fernet import Fernet, InvalidToken
from app.core.config import settings
from app.core.privacy import cipher as _CIPHER
from threading import RLock
from collections import OrderedDict
import re
from pathlib import Path
from typing import Any, Dict, List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


RAG_ROOT = Path(os.environ.get("RAG_DATA_DIR", str(Path(__file__).resolve().parents[4] / "data" / "rag")))
RAG_ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)


class PolicyRAG:
    def __init__(self) -> None:
        self._indexes: Dict[str, Dict[str, Any]] = OrderedDict()
        self._lock = RLock()

    @staticmethod
    def _chunk_page(text: str, page: int, max_chars: int = 1800, overlap: int = 250) -> List[Dict[str, Any]]:
        text = re.sub(r"\s+", " ", text or "").strip()
        if not text:
            return []
        chunks: List[Dict[str, Any]] = []
        start = 0
        while start < len(text):
            end = min(len(text), start + max_chars)
            if end < len(text):
                boundary = text.rfind(". ", start, end)
                if boundary > start + 700:
                    end = boundary + 1
            piece = text[start:end].strip()
            if piece:
                chunks.append({"chunk_id": f"p{page}-{len(chunks)+1}", "page_number": page, "text": piece})
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)
        return chunks

    @staticmethod
    def _build_vectorizer(texts: List[str]) -> TfidfVectorizer:
        """Build a robust vectorizer even for tiny/mostly numeric policy chunks."""
        try:
            vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=12000)
            vectorizer.fit(texts)
            return vectorizer
        except ValueError as exc:
            if "empty vocabulary" not in str(exc).lower():
                raise
            # Some short policy fragments contain mostly numbers/acronyms.
            # Fall back to an unrestricted token vocabulary instead of failing indexing.
            vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(1, 3), max_features=12000)
            vectorizer.fit(texts)
            return vectorizer

    def index_document(self, document_id: str, pages: List[Dict[str, Any]], file_name: str) -> Dict[str, Any]:
        chunks: List[Dict[str, Any]] = []
        for page in pages:
            chunks.extend(self._chunk_page(page.get("text", ""), int(page.get("page_number", 1))))

        if not chunks:
            raise ValueError("No readable text was extracted from the document.")

        texts = [c["text"] for c in chunks]
        vectorizer = self._build_vectorizer(texts)
        matrix = vectorizer.fit_transform(texts)
        index = {"file_name": file_name, "chunks": chunks, "vectorizer": vectorizer, "matrix": matrix}
        # Persist the source chunks only; the vectorizer is rebuilt lazily after restart.
        path = RAG_ROOT / f"{document_id}.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(_CIPHER.encrypt(json.dumps({"file_name": file_name, "chunks": chunks}, ensure_ascii=False).encode("utf-8")))
        tmp.chmod(0o600)
        tmp.replace(path)
        self._remember(document_id, index)
        return {"chunks": len(chunks), "pages": len(pages)}

    def _remember(self, document_id, index):
        with self._lock:
            self._indexes[document_id] = index
            self._indexes.move_to_end(document_id)
            while len(self._indexes) > 16:
                self._indexes.popitem(last=False)

    def _load_from_disk(self, document_id: str) -> bool:
        path = RAG_ROOT / f"{document_id}.json"
        if not path.exists():
            return False
        try:
            payload = json.loads(_CIPHER.decrypt(path.read_bytes()))
        except (InvalidToken, ValueError, OSError):
            return False
        chunks = payload.get("chunks", [])
        if not chunks:
            return False
        texts = [c["text"] for c in chunks]
        vectorizer = self._build_vectorizer(texts)
        matrix = vectorizer.fit_transform(texts)
        self._remember(document_id, {"file_name": payload.get("file_name", "policy.pdf"), "chunks": chunks, "vectorizer": vectorizer, "matrix": matrix})
        return True

    def _get_index(self, document_id):
        with self._lock:
            if document_id not in self._indexes and not self._load_from_disk(document_id):
                return None
            self._indexes.move_to_end(document_id)
            return self._indexes[document_id]

    def delete_document(self, document_id):
        with self._lock:
            self._indexes.pop(document_id, None)
            (RAG_ROOT / f"{document_id}.json").unlink(missing_ok=True)
            (RAG_ROOT / f"{document_id}.tmp").unlink(missing_ok=True)

    def retrieve(self, document_id: str, question: str, top_k: int = 6) -> List[Dict[str, Any]]:
        idx = self._get_index(document_id)
        if idx is None:
            return []
        query_vec = idx["vectorizer"].transform([question])
        scores = cosine_similarity(query_vec, idx["matrix"])[0]
        order = scores.argsort()[::-1]
        results = []
        for i in order[:top_k]:
            score = float(scores[i])
            if score <= 0:
                continue
            item = dict(idx["chunks"][int(i)])
            item["relevance"] = round(score, 4)
            item["file_name"] = idx["file_name"]
            results.append(item)
        return results

    def get_document_text(self, document_id: str) -> str:
        idx = self._get_index(document_id)
        if idx is None:
            return ""
        return "\n\n".join(f"Page {c['page_number']}: {c['text']}" for c in idx["chunks"])[:100000]

    def get_stats(self, document_id: str) -> Dict[str, Any]:
        idx = self._get_index(document_id)
        if idx is None:
            return {"indexed": False, "chunks": 0}
        pages = sorted({c["page_number"] for c in idx["chunks"]})
        return {"indexed": True, "chunks": len(idx["chunks"]), "pages": len(pages), "file_name": idx["file_name"]}


policy_rag = PolicyRAG()
