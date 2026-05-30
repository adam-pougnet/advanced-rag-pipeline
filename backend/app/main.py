from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import dashboard, documents, evaluation, query
from app.core.config import get_settings
from app.db.database import init_db
from app.schemas.query import HealthResponse


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Production-style RAG pipeline with hybrid retrieval, reranking, citations, and evaluation metrics.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def optional_api_key_auth(request: Request, call_next):
    public_paths = {"/health", "/docs", "/openapi.json", "/redoc"}
    if settings.api_key and request.url.path not in public_paths:
        if request.headers.get("x-api-key") != settings.api_key:
            return JSONResponse(status_code=401, content={"detail": "Invalid or missing API key."})
    return await call_next(request)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        details={
            "embedding_provider": settings.embedding_provider,
            "generation_provider": settings.generation_provider,
            "reranker_provider": settings.reranker_provider,
        },
    )


app.include_router(documents.router, prefix=settings.api_prefix)
app.include_router(query.router, prefix=settings.api_prefix)
app.include_router(evaluation.router, prefix=settings.api_prefix)
app.include_router(dashboard.router, prefix=settings.api_prefix)
