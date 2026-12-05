"""Chat model factory shared by the grader, rewriter and generator nodes."""
from functools import lru_cache

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_ollama import ChatOllama

from backend.config import get_settings


@lru_cache
def get_llm() -> BaseChatModel:
    settings = get_settings()
    if settings.llm_provider == "groq":
        if not settings.groq_api_key.strip():
            raise ValueError("GROQ_API_KEY must be set when LLM_PROVIDER=groq.")
        from langchain_groq import ChatGroq

        return ChatGroq(
            model=settings.groq_model,
            api_key=settings.groq_api_key,
            temperature=settings.llm_temperature,
        )

    return ChatOllama(
        model=settings.llm_model,
        base_url=settings.ollama_base_url,
        temperature=settings.llm_temperature,
    )
