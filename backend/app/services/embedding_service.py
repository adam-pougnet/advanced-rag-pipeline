from __future__ import annotations

from typing import Iterable

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer

from app.core.config import get_settings


class EmbeddingService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._local_model = None
        self._openai_client = None
        self._hash_vectorizer = HashingVectorizer(
            n_features=self.settings.hash_embedding_dimensions,
            alternate_sign=False,
            norm="l2",
        )

    def embed_texts(self, texts: Iterable[str]) -> list[list[float]]:
        text_list = [text or "" for text in texts]
        if not text_list:
            return []

        provider = self.settings.embedding_provider.lower()
        if provider == "openai" and self.settings.openai_api_key:
            return self._embed_openai(text_list)
        if provider in {"sentence-transformers", "sentence_transformers", "local"}:
            return self._embed_sentence_transformers(text_list)
        return self._embed_hash(text_list)

    def embed_query(self, query: str) -> list[float]:
        return self.embed_texts([query])[0]

    def _embed_openai(self, texts: list[str]) -> list[list[float]]:
        if self._openai_client is None:
            from openai import OpenAI

            self._openai_client = OpenAI(api_key=self.settings.openai_api_key)
        response = self._openai_client.embeddings.create(model=self.settings.openai_embedding_model, input=texts)
        return [item.embedding for item in response.data]

    def _embed_sentence_transformers(self, texts: list[str]) -> list[list[float]]:
        if self._local_model is None:
            from sentence_transformers import SentenceTransformer

            self._local_model = SentenceTransformer(self.settings.local_embedding_model)
        vectors = self._local_model.encode(texts, normalize_embeddings=True)
        return vectors.tolist()

    def _embed_hash(self, texts: list[str]) -> list[list[float]]:
        matrix = self._hash_vectorizer.transform(texts)
        dense = matrix.astype(np.float32).toarray()
        return dense.tolist()
