from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.core.config import get_settings


@dataclass
class VectorHit:
    chunk_id: str
    text: str
    metadata: dict[str, Any]
    score: float


class VectorStoreService:
    def __init__(self) -> None:
        settings = get_settings()
        Path(settings.chroma_path).mkdir(parents=True, exist_ok=True)
        import chromadb
        from chromadb.config import Settings as ChromaSettings

        self.client = chromadb.PersistentClient(
            path=settings.chroma_path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name="document_chunks",
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_chunks(
        self,
        ids: list[str],
        texts: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
    ) -> None:
        if not ids:
            return
        self.collection.upsert(ids=ids, documents=texts, embeddings=embeddings, metadatas=metadatas)

    def delete_document(self, document_id: str) -> None:
        self.collection.delete(where={"document_id": document_id})

    def query(self, query_embedding: list[float], top_k: int) -> list[VectorHit]:
        collection_size = self.collection.count()
        if collection_size == 0:
            return []
        raw = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, collection_size),
            include=["documents", "metadatas", "distances"],
        )
        ids = raw.get("ids", [[]])[0] or []
        documents = raw.get("documents", [[]])[0] or []
        metadatas = raw.get("metadatas", [[]])[0] or []
        distances = raw.get("distances", [[]])[0] or []

        hits: list[VectorHit] = []
        for chunk_id, text, metadata, distance in zip(ids, documents, metadatas, distances):
            score = max(0.0, 1.0 - float(distance))
            hits.append(VectorHit(chunk_id=chunk_id, text=text, metadata=metadata or {}, score=score))
        return hits
