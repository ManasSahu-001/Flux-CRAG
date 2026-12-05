"""HTTP routes: health, graph topology, knowledge-base stats and the streaming ask endpoint."""
import json
from threading import Lock

from fastapi import APIRouter, HTTPException, Query, Request
from sse_starlette.sse import EventSourceResponse

from backend.api.rate_limit import ask_limiter, client_ip
from backend.config import get_settings
from backend.graph import get_topology
from backend.ingestion.indexer import collection_count
from backend.runner import stream_run
from backend.vectorstore import get_vectorstore

router = APIRouter(prefix="/api")

_runs_lock = Lock()
_active_runs = 0


def _acquire_run_slot(limit: int) -> None:
    global _active_runs
    if limit <= 0:
        return
    with _runs_lock:
        if _active_runs >= limit:
            raise HTTPException(
                status_code=429,
                detail="Server is busy handling active runs. Please retry in a few seconds.",
                headers={"Retry-After": "5"},
            )
        _active_runs += 1


def _release_run_slot(limit: int) -> None:
    global _active_runs
    if limit <= 0:
        return
    with _runs_lock:
        _active_runs = max(0, _active_runs - 1)


@router.get("/health")
def health() -> dict:
    """Liveness plus the models and index size shown in the dashboard header."""
    settings = get_settings()
    try:
        chunks = collection_count()
        status = "ok"
    except Exception:
        chunks = None
        status = "degraded"
    return {
        "status": status,
        "app": settings.app_name,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.active_llm_model,
        "embedding_provider": settings.embedding_provider,
        "embedding_model": settings.active_embedding_model,
        "web_search_provider": settings.web_search_provider,
        "chunks_indexed": chunks,
    }


@router.get("/graph")
def graph() -> dict:
    """Nodes and edges of the agent graph, so the UI never hard-codes them."""
    return get_topology()


@router.get("/knowledge-base")
def knowledge_base() -> dict:
    """Which source files are indexed and how many chunks each contributed."""
    data = get_vectorstore().get(include=["metadatas"])
    counts: dict[str, int] = {}
    for metadata in data.get("metadatas") or []:
        source = (metadata or {}).get("source", "unknown")
        counts[source] = counts.get(source, 0) + 1
    return {
        "total_chunks": sum(counts.values()),
        "sources": [{"source": name, "chunks": n} for name, n in sorted(counts.items())],
    }


@router.get("/ask")
def ask(request: Request, question: str = Query(..., max_length=500)):
    """Run the agent and stream every step as Server-Sent Events."""
    cleaned = question.strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail="Question must not be empty.")

    settings = get_settings()
    ask_limiter.check(
        client_ip(request),
        max_requests=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )
    _acquire_run_slot(settings.max_concurrent_runs)

    def event_stream():
        try:
            for item in stream_run(cleaned):
                yield {"event": item["type"], "data": json.dumps(item)}
        finally:
            _release_run_slot(settings.max_concurrent_runs)

    return EventSourceResponse(event_stream())
