"""Web search node: DuckDuckGo (default) or Tavily fallback when local retrieval fails grading."""
import httpx
from ddgs import DDGS
from langchain_core.documents import Document

from backend.config import get_settings
from backend.events import NodeName, Status, build_event, emit
from backend.state import GraphState

SNIPPET_PREVIEW_CHARS = 160
TAVILY_SEARCH_URL = "https://api.tavily.com/search"


def _search_tavily(query: str, max_results: int, api_key: str) -> list[dict]:
    """Query Tavily's REST search API and normalize hits to title/href/body dicts."""
    response = httpx.post(
        TAVILY_SEARCH_URL,
        json={
            "api_key": api_key,
            "query": query,
            "max_results": max_results,
            "search_depth": "basic",
        },
        timeout=15.0,
    )
    response.raise_for_status()
    results = response.json().get("results", [])
    return [
        {
            "title": item.get("title") or item.get("url", ""),
            "href": item.get("url", ""),
            "body": item.get("content", ""),
        }
        for item in results
    ]


def _search_web(query: str, max_results: int) -> list[dict]:
    """Run web search using the configured provider. Returns dicts with title, href and body keys."""
    settings = get_settings()
    if settings.web_search_provider == "tavily":
        api_key = settings.tavily_api_key.strip()
        if not api_key:
            raise ValueError("TAVILY_API_KEY must be set when WEB_SEARCH_PROVIDER=tavily.")
        return _search_tavily(query, max_results, api_key)

    return list(DDGS().text(query, max_results=max_results, backend=settings.web_search_backend))


def _to_documents(results: list[dict]) -> list[Document]:
    """Convert raw search hits into Documents tagged with origin='web'."""
    documents = []
    for result in results:
        body = (result.get("body") or "").strip()
        if not body:
            continue
        url = result.get("href", "")
        title = result.get("title") or url
        documents.append(
            Document(
                page_content=f"{title}\n{body}",
                metadata={"source": url, "url": url, "title": title, "origin": "web"},
            )
        )
    return documents


def web_search(state: GraphState) -> dict:
    """LangGraph node: fetch web results and merge them with any chunks that already passed grading.

    Network failures never crash the graph: the node reports a FAILED event and
    returns whatever context already exists.
    """
    settings = get_settings()
    query = state.get("search_query") or state["question"]
    existing = state.get("documents", [])
    provider_label = "Tavily" if settings.web_search_provider == "tavily" else "DuckDuckGo"

    emit(
        build_event(
            NodeName.WEB_SEARCH,
            Status.STARTED,
            f"Web search fallback: querying {provider_label}...",
            {"query": query, "provider": settings.web_search_provider},
        )
    )

    try:
        web_docs = _to_documents(_search_web(query, settings.web_search_max_results))
    except Exception as exc:  # offline, rate-limited, etc.
        web_docs = []
        emit(
            build_event(
                NodeName.WEB_SEARCH,
                Status.FAILED,
                f"Web search failed ({exc.__class__.__name__}: {str(exc)[:120]})",
                {"error": str(exc)},
            )
        )

    emit(
        build_event(
            NodeName.WEB_SEARCH,
            Status.COMPLETED,
            f"Fetched {len(web_docs)} web result(s)",
            {
                "count": len(web_docs),
                "results": [
                    {
                        "title": d.metadata["title"],
                        "url": d.metadata["url"],
                        "snippet": d.page_content[:SNIPPET_PREVIEW_CHARS].replace("\n", " "),
                    }
                    for d in web_docs
                ],
            },
        )
    )

    return {"documents": existing + web_docs, "used_web_search": True}
