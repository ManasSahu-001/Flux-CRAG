import types

import numpy as np
import pytest

from backend import embeddings as embeddings_module
from backend import llm as llm_module
from backend.config import Settings
from backend.nodes import web_search


def test_settings_active_model_properties():
    default_cfg = Settings(_env_file=None)
    assert default_cfg.llm_provider == "ollama"
    assert default_cfg.embedding_provider == "ollama"
    assert default_cfg.web_search_provider == "ddgs"
    assert default_cfg.active_llm_model == default_cfg.llm_model
    assert default_cfg.active_embedding_model == default_cfg.embedding_model

    cloud_cfg = Settings(
        _env_file=None,
        llm_provider="groq",
        groq_model="llama-3.3-70b-versatile",
        embedding_provider="fastembed",
        fastembed_model="BAAI/bge-small-en-v1.5",
    )
    assert cloud_cfg.active_llm_model == "llama-3.3-70b-versatile"
    assert cloud_cfg.active_embedding_model == "BAAI/bge-small-en-v1.5"


def test_get_llm_requires_groq_key_and_selects_groq(monkeypatch):
    llm_module.get_llm.cache_clear()
    monkeypatch.setattr(
        llm_module,
        "get_settings",
        lambda: Settings(_env_file=None, llm_provider="groq", groq_api_key=""),
    )
    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        llm_module.get_llm()

    created = {}

    class FakeChatGroq:
        def __init__(self, **kwargs):
            created.update(kwargs)

    fake_pkg = types.SimpleNamespace(ChatGroq=FakeChatGroq)
    monkeypatch.setitem(__import__("sys").modules, "langchain_groq", fake_pkg)
    monkeypatch.setattr(
        llm_module,
        "get_settings",
        lambda: Settings(
            _env_file=None,
            llm_provider="groq",
            groq_api_key="test-key",
            groq_model="llama-3.1-8b-instant",
            llm_temperature=0.0,
        ),
    )

    llm_module.get_llm.cache_clear()
    instance = llm_module.get_llm()
    assert isinstance(instance, FakeChatGroq)
    assert created == {"model": "llama-3.1-8b-instant", "api_key": "test-key", "temperature": 0.0}
    llm_module.get_llm.cache_clear()


def test_get_embeddings_selects_fastembed(monkeypatch):
    class FakeTextEmbedding:
        def __init__(self, model_name):
            self.model_name = model_name

        def embed(self, texts):
            return [np.array([0.1, 0.2]) for _ in texts]

        def query_embed(self, text):
            return iter([np.array([0.3, 0.4])])

    fake_pkg = types.SimpleNamespace(TextEmbedding=FakeTextEmbedding)
    monkeypatch.setitem(__import__("sys").modules, "fastembed", fake_pkg)
    monkeypatch.setattr(
        embeddings_module,
        "get_settings",
        lambda: Settings(_env_file=None, embedding_provider="fastembed", fastembed_model="BAAI/bge-small-en-v1.5"),
    )

    embeddings_module.get_embeddings.cache_clear()
    emb = embeddings_module.get_embeddings()
    assert emb.embed_documents(["hello"]) == [[0.1, 0.2]]
    assert emb.embed_query("hello") == [0.3, 0.4]
    embeddings_module.get_embeddings.cache_clear()


def test_search_web_uses_tavily_when_configured(monkeypatch):
    monkeypatch.setattr(
        web_search,
        "get_settings",
        lambda: Settings(_env_file=None, web_search_provider="tavily", tavily_api_key=""),
    )
    with pytest.raises(ValueError, match="TAVILY_API_KEY"):
        web_search._search_web("test", 3)

    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "results": [
                    {"title": "Result 1", "url": "https://example.com/1", "content": "Snippet 1"}
                ]
            }

    def fake_post(url, json, timeout):
        captured["url"] = url
        captured["json"] = json
        return FakeResponse()

    monkeypatch.setattr(web_search.httpx, "post", fake_post)
    monkeypatch.setattr(
        web_search,
        "get_settings",
        lambda: Settings(_env_file=None, web_search_provider="tavily", tavily_api_key="tvly-test"),
    )

    hits = web_search._search_web("CRAG", 2)
    assert captured["url"] == web_search.TAVILY_SEARCH_URL
    assert captured["json"]["max_results"] == 2
    assert hits == [{"title": "Result 1", "href": "https://example.com/1", "body": "Snippet 1"}]
