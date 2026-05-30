from __future__ import annotations

from functools import lru_cache
from typing import List, Optional, Union

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Advanced RAG Pipeline"
    app_env: str = "development"
    api_prefix: str = ""
    api_key: Optional[str] = None
    cors_origins: List[str] = Field(default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"])

    database_url: str = "sqlite:///./rag_app.db"
    chroma_path: str = "./chroma"
    upload_dir: str = "./uploads"

    embedding_provider: str = "hash"
    openai_api_key: Optional[str] = None
    openai_embedding_model: str = "text-embedding-3-small"
    local_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    hash_embedding_dimensions: int = 384

    generation_provider: str = "extractive"
    openai_chat_model: str = "gpt-4o-mini"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"

    vector_weight: float = 0.65
    keyword_weight: float = 0.35
    candidate_top_k: int = 24
    rerank_top_k: int = 8
    context_top_k: int = 5
    reranker_provider: str = "heuristic"
    cross_encoder_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    low_confidence_threshold: float = 0.42

    max_upload_mb: int = 25
    chunk_target_chars: int = 1100
    chunk_overlap_chars: int = 180

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Union[str, list[str]]) -> list[str]:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
