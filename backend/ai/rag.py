import json
from pathlib import Path
from typing import Any
import chromadb

from src.config import settings

COLLECTION_NAME = "agri_knowledge"


class AgriKnowledgeBase:
    """ChromaDB-backed agricultural advisory retriever with JSON fallback."""

    def __init__(self) -> None:
        self._client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
        self._collection = self._client.get_or_create_collection(name=COLLECTION_NAME)

    def seed_from_file(self, json_path: str | None = None) -> int:
        """Load seed advisories into ChromaDB idempotently."""
        path = Path(json_path or settings.AGRI_SEEDS_PATH)
        if not path.exists():
            return 0
        with path.open("r", encoding="utf-8") as f:
            records = json.load(f)

        ids = [r["id"] for r in records]
        documents = [
            f"Crop: {r['crop']}. Topic: {r['topic']}. Region: {r['region']}. Advice: {r['advice']}"
            for r in records
        ]
        metadatas = [
            {"crop": r["crop"], "topic": r["topic"], "region": r["region"]}
            for r in records
        ]
        self._collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        return len(ids)

    def search(self, query: str, crop: str = "", top_k: int = 3) -> list[dict[str, Any]]:
        """Retrieve top relevant agricultural advisories."""
        search_text = f"{crop} {query}".strip()
        try:
            count = self._collection.count()
            if count == 0:
                self.seed_from_file()
            res = self._collection.query(query_texts=[search_text], n_results=min(top_k, max(1, self._collection.count())))
            docs = (res.get("documents") or [[]])[0]
            metas = (res.get("metadatas") or [[]])[0]
            return [
                {"advice": doc, "crop": (meta or {}).get("crop", ""), "topic": (meta or {}).get("topic", "")}
                for doc, meta in zip(docs, metas)
            ]
        except Exception:
            return self._keyword_fallback(query, crop, top_k)

    def _keyword_fallback(self, query: str, crop: str, top_k: int) -> list[dict[str, Any]]:
        path = Path(settings.AGRI_SEEDS_PATH)
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8") as f:
            records = json.load(f)
        q_words = set(f"{crop} {query}".lower().split())
        scored = []
        for r in records:
            haystack = f"{r['crop']} {r['topic']} {r['advice']}".lower()
            score = sum(1 for w in q_words if w in haystack)
            scored.append((score, r))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {"advice": r["advice"], "crop": r["crop"], "topic": r["topic"]}
            for _, r in scored[:top_k]
        ]
