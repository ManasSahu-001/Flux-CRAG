"""Verify the configured stack: LLM, embeddings, ChromaDB index and web search config.

Usage (from the repo root):
    python -m scripts.healthcheck
"""
import json
import sys
import urllib.error
import urllib.request

from backend.config import get_settings


def _installed_models(base_url: str) -> list[str]:
    with urllib.request.urlopen(f"{base_url}/api/tags", timeout=5) as resp:
        payload = json.load(resp)
    return [m["name"] for m in payload.get("models", [])]


def _has_model(installed: list[str], wanted: str) -> bool:
    candidates = {wanted} if ":" in wanted else {wanted, f"{wanted}:latest"}
    return any(name in candidates for name in installed)


def main() -> int:
    settings = get_settings()
    ok = True
    needs_ollama = settings.llm_provider == "ollama" or settings.embedding_provider == "ollama"

    installed: list[str] = []
    if needs_ollama:
        print(f"[check] Ollama at {settings.ollama_base_url}")
        try:
            installed = _installed_models(settings.ollama_base_url)
            print("  [ OK ] Ollama is reachable")
        except (urllib.error.URLError, OSError) as exc:
            print(f"  [FAIL] Cannot reach Ollama: {exc}")
            print("         Start the Ollama app (or run: ollama serve) and retry.")
            return 1

        if settings.llm_provider == "ollama":
            if _has_model(installed, settings.llm_model):
                print(f"  [ OK ] LLM model '{settings.llm_model}' is installed")
            else:
                print(f"  [FAIL] LLM model '{settings.llm_model}' is missing -> run: ollama pull {settings.llm_model}")
                ok = False

        if settings.embedding_provider == "ollama":
            if _has_model(installed, settings.embedding_model):
                print(f"  [ OK ] Embedding model '{settings.embedding_model}' is installed")
            else:
                print(
                    f"  [FAIL] Embedding model '{settings.embedding_model}' is missing -> "
                    f"run: ollama pull {settings.embedding_model}"
                )
                ok = False

    if settings.llm_provider == "groq":
        if settings.groq_api_key.strip():
            print(f"  [ OK ] Groq configured (model '{settings.groq_model}')")
        else:
            print("  [FAIL] LLM_PROVIDER=groq requires GROQ_API_KEY in .env")
            ok = False

    if settings.embedding_provider == "fastembed":
        print(f"  [ OK ] FastEmbed configured (model '{settings.fastembed_model}')")

    if settings.web_search_provider == "tavily":
        if settings.tavily_api_key.strip():
            print("  [ OK ] Tavily web search configured")
        else:
            print("  [FAIL] WEB_SEARCH_PROVIDER=tavily requires TAVILY_API_KEY in .env")
            ok = False
    else:
        print(f"  [ OK ] DuckDuckGo web search configured (backend='{settings.web_search_backend}')")

    print(f"[check] ChromaDB at {settings.chroma_dir}")
    from backend.ingestion.indexer import collection_count

    count = collection_count()
    if count > 0:
        print(f"  [ OK ] Collection '{settings.collection_name}' holds {count} chunk(s)")
    else:
        print("  [FAIL] Collection is empty -> run: python -m scripts.ingest --reset")
        ok = False

    llm_ready = (settings.llm_provider == "ollama" and _has_model(installed, settings.llm_model)) or (
        settings.llm_provider == "groq" and bool(settings.groq_api_key.strip())
    )
    if llm_ready:
        print(f"[check] Pinging {settings.llm_provider} LLM...")
        from backend.llm import get_llm

        reply = get_llm().invoke("Reply with the single word: ready")
        print(f"  [ OK ] LLM replied: {str(reply.content).strip()[:60]}")

    print("[check] All good." if ok else "[check] Fix the items marked FAIL above.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
