"""Central, typed configuration for Flux-CRAG.

All values can be overridden through environment variables or a local `.env` file.
"""
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Server ---
    app_name: str = "Flux-CRAG"
    host: str = "127.0.0.1"
    port: int = 8000

    # --- Provider Selection ---
    llm_provider: Literal["ollama", "groq"] = "ollama"
    embedding_provider: Literal["ollama", "fastembed"] = "ollama"
    web_search_provider: Literal["ddgs", "tavily"] = "ddgs"

    # --- Local LLM (Ollama) ---
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "llama3.1:8b"
    embedding_model: str = "nomic-embed-text"
    llm_temperature: float = 0.0

    # --- Optional Cloud / In-Process Providers ---
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"
    fastembed_model: str = "BAAI/bge-small-en-v1.5"
    tavily_api_key: str = ""

    # --- Storage ---
    chroma_dir: Path = BASE_DIR / "data" / "chroma"
    docs_dir: Path = BASE_DIR / "data" / "documents"
    collection_name: str = "flux_crag_docs"

    # --- Retrieval ---
    retrieval_k: int = 4
    chunk_size: int = 800
    chunk_overlap: int = 120

    # --- Corrective RAG behaviour ---
    min_relevant_docs: int = 1
    max_rewrite_attempts: int = 2
    web_search_max_results: int = 3
    web_search_backend: str = "auto"

    # --- Public API rate limiting ---
    rate_limit_requests: int = 10
    rate_limit_window_seconds: int = 60
    max_concurrent_runs: int = 4

    @property
    def active_llm_model(self) -> str:
        return self.groq_model if self.llm_provider == "groq" else self.llm_model

    @property
    def active_embedding_model(self) -> str:
        return self.fastembed_model if self.embedding_provider == "fastembed" else self.embedding_model


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
