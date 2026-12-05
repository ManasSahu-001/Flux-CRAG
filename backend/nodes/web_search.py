"""Web search node: DuckDuckGo (default) or Tavily fallback when local retrieval fails grading."""
from concurrent.futures import ThreadPoolExecutor
import html
import re

import httpx
from ddgs import DDGS
from langchain_core.documents import Document

from backend.config import get_settings
from backend.events import NodeName, Status, build_event, emit
from backend.state import GraphState

SNIPPET_PREVIEW_CHARS = 160
PAGE_EXCERPT_CHARS = 2400
PAGE_FETCH_TIMEOUT = 4.0
TAVILY_SEARCH_URL = "https://api.tavily.com/search"
HTTP_HEADERS = {"User-Agent": "Flux-CRAG/1.0 (https://github.com/ManasSahu-001/Flux-CRAG)"}

_NOISE_TAG_RE = re.compile(r"(?is)<(script|style|noscript|nav|header|footer|aside)[^>]*>.*?</\1>")
_MAIN_REGION_RE = re.compile(r"(?is)<(article|main)[^>]*>(.*?)</\1>")
_BLOCK_RE = re.compile(r"(?is)<(?:p|h[1-4]|pre|li|td|th)[^>]*>(.*?)</(?:p|h[1-4]|pre|li|td|th)>")
_TAG_RE = re.compile(r"(?s)<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")


def _extract_readable_text(raw_html: str, max_chars: int = PAGE_EXCERPT_CHARS) -> str:
    """Pull readable article/table text from HTML while dropping nav, scripts and boilerplate."""
    cleaned = _NOISE_TAG_RE.sub(" ", raw_html)
    region_match = _MAIN_REGION_RE.search(cleaned)
    region = region_match.group(2) if region_match else cleaned

    blocks = _BLOCK_RE.findall(region)
    lines: list[str] = []
    for block in blocks or [region]:
        text = _WHITESPACE_RE.sub(" ", html.unescape(_TAG_RE.sub(" ", block))).strip()
        if len(text) >= 16 or any(sym in text for sym in ("=", "∫")):
            lines.append(text)
    return "\n".join(lines)[:max_chars]


def _fetch_page_excerpt(url: str, max_chars: int = PAGE_EXCERPT_CHARS) -> str:
    """Fetch a web result URL and extract readable text; returns '' on any failure."""
    if not url.startswith(("http://", "https://")):
        return ""
    try:
        response = httpx.get(
            url,
            headers=HTTP_HEADERS,
            timeout=PAGE_FETCH_TIMEOUT,
            follow_redirects=True,
        )
        response.raise_for_status()
        if "html" not in response.headers.get("content-type", "text/html").lower():
            return ""
        return _extract_readable_text(response.text, max_chars=max_chars)
    except Exception:
        return ""


def _enrich_hit(hit: dict) -> dict:
    """Attach extracted page content to a ddgs hit while preserving its search snippet."""
    snippet = (hit.get("body") or "").strip()
    url = hit.get("href", "")
    excerpt = _fetch_page_excerpt(url)
    if not excerpt:
        return hit
    if snippet and snippet[:80] not in excerpt:
        combined = f"{snippet}\n\n{excerpt}"
    else:
        combined = excerpt
    return {**hit, "body": combined[: PAGE_EXCERPT_CHARS + 400]}


def _ddgs_backends(configured: str) -> list[str]:
    """Ordered ddgs engines to try so transient per-engine rate limits self-heal."""
    candidates = [configured, "bing", "yahoo", "duckduckgo"]
    seen: list[str] = []
    for name in candidates:
        if name and name not in seen:
            seen.append(name)
    return seen


def _search_ddgs(query: str, max_results: int, backend: str) -> list[dict]:
    """Run ddgs search across fallback backends and enrich top hits with page excerpts."""
    last_exc: Exception | None = None
    hits: list[dict] = []
    for engine in _ddgs_backends(backend):
        try:
            hits = list(DDGS().text(query, max_results=max_results, backend=engine))
            if hits:
                break
        except Exception as exc:
            last_exc = exc
    if not hits and last_exc is not None:
        raise last_exc
    if not hits:
        return []

    with ThreadPoolExecutor(max_workers=min(3, len(hits))) as pool:
        return list(pool.map(_enrich_hit, hits))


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

    return _search_ddgs(query, max_results, settings.web_search_backend)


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
