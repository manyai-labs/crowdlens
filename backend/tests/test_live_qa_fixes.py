"""Regression tests for bugs discovered during live product-launch E2E testing."""

from __future__ import annotations

import pytest

from app.services.web_discovery import discover_web_sources
from app.services.workflow_execution import WorkflowHalt
from app.storage.embedding_service import EmbeddingService
from app.storage.ner_extractor import NERExtractor
from app.storage.sqlite_graph_storage import SqliteGraphStorage


def test_ner_extractor_adapts_on_token_limit_truncation_and_propagates_workflow_halt():
    calls = []

    class _TruncateOnceLLM:
        def chat_json(self, messages, temperature=0.1, max_tokens=4096, **kwargs):
            calls.append({"max_tokens": max_tokens, "msg_count": len(messages), "last": messages[-1]["content"]})
            if len(calls) == 1:
                raise ValueError("LLM JSON output was truncated at the token limit")
            return {
                "entities": [{"name": "OpenAI", "type": "Organization", "attributes": {}}],
                "relations": [],
            }

    ontology = {
        "entity_types": [{"name": "Organization", "description": "Org"}],
        "relation_types": [],
    }
    extractor = NERExtractor(llm_client=_TruncateOnceLLM(), max_retries=2)
    out = extractor.extract("OpenAI launched an ad-supported tier.", ontology)
    assert out.get("failed") is not True
    assert len(out["entities"]) == 1
    assert len(calls) == 2
    assert calls[0]["max_tokens"] == 4096
    assert calls[1]["max_tokens"] == 8192
    assert "truncated at the token limit" in calls[1]["last"]

    # WorkflowHalt must propagate immediately without retrying
    halt_calls = []

    class _HaltingLLM:
        def chat_json(self, messages, **kwargs):
            halt_calls.append(1)
            raise WorkflowHalt("request_limit", "wf_test")

    halting = NERExtractor(llm_client=_HaltingLLM(), max_retries=2)
    with pytest.raises(WorkflowHalt):
        halting.extract("OpenAI launched an ad-supported tier.", ontology)
    assert len(halt_calls) == 1


def test_sqlite_graph_storage_deduplicates_relations_on_incremental_retry(tmp_path):
    class _StubNER:
        def extract_batch(self, chunks, ontology):
            return [
                {
                    "entities": [
                        {"name": "OpenAI", "type": "Organization", "attributes": {}},
                        {"name": "ChatGPT", "type": "Product", "attributes": {}},
                    ],
                    "relations": [
                        {
                            "source": "OpenAI",
                            "target": "ChatGPT",
                            "type": "LAUNCHES",
                            "fact": "OpenAI tests ads inside ChatGPT free tier.",
                        }
                    ],
                }
                for _ in chunks
            ]

    storage = SqliteGraphStorage(
        db_path=str(tmp_path / "graph.db"),
        embedding_service=EmbeddingService(provider="none"),
        ner_extractor=_StubNER(),
    )
    graph_id = storage.create_graph("Test Launch Graph")
    storage.set_ontology(
        graph_id,
        {
            "entity_types": [
                {"name": "Organization", "description": "Org"},
                {"name": "Product", "description": "Prod"},
            ],
            "edge_types": [{"name": "LAUNCHES", "description": "Launches"}],
        },
    )

    # Simulate an initial batch write followed by an incremental retry replaying the exact same document chunk
    doc_a = [{"document_id": "doc_a", "filename": "launch_announcement.md", "chunk_index": 0}]
    storage.add_text_batch(graph_id, ["OpenAI tests ads inside ChatGPT free tier."], chunk_metadata=doc_a)
    g1 = storage.get_graph_data(graph_id)
    assert g1["node_count"] == 2
    assert g1["edge_count"] == 1

    storage.add_text_batch(graph_id, ["OpenAI tests ads inside ChatGPT free tier."], chunk_metadata=doc_a)
    g2 = storage.get_graph_data(graph_id)
    assert g2["node_count"] == 2
    assert g2["edge_count"] == 1  # Must stay 1 for same-document retry, never double to 2!

    # A second distinct document corroborating the same fact must preserve its own provenance edge
    doc_b = [{"document_id": "doc_b", "filename": "analyst_review.md", "chunk_index": 0}]
    storage.add_text_batch(graph_id, ["OpenAI tests ads inside ChatGPT free tier."], chunk_metadata=doc_b)
    g3 = storage.get_graph_data(graph_id)
    assert g3["node_count"] == 2
    assert g3["edge_count"] == 2
    filenames = {edge.get("provenance", {}).get("filename") for edge in g3["edges"]}
    assert filenames == {"launch_announcement.md", "analyst_review.md"}


def test_web_discovery_skips_app_store_listings(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    def fake_fetcher(url, **kwargs):
        if "hn.algolia.com" in url:
            return {
                "hits": [
                    {"url": "https://apps.apple.com/us/app/chatgpt/id6448311069", "title": "ChatGPT on App Store"},
                    {"url": "https://play.google.com/store/apps/details?id=com.openai.chatgpt", "title": "ChatGPT Play Store"},
                    {"url": "https://example.org/chatgpt-ads-analysis", "title": "ChatGPT Ad Tier Analysis"},
                ]
            }
        if "en.wikipedia.org" in url:
            return {"query": {"search": []}}
        raise AssertionError(url)

    res = discover_web_sources("ChatGPT ads launch", limit=5, fetcher=fake_fetcher)
    urls = [item["url"] for item in res["sources"]]
    assert urls == ["https://example.org/chatgpt-ads-analysis"]


def test_judge_panel_canonical_order_and_clean_word_boundary_clipping():
    from app.services.judge_panel_service import _clip_text, resolve_judge_selection

    _, selected = resolve_judge_selection(preset_id="product_launch_board")
    assert [j["code"] for j in selected] == ["J1", "J2", "J3", "J4"]

    sample = "One two three four five six seven eight nine ten eleven twelve"
    clipped = _clip_text(sample, 32)
    assert clipped.endswith("…")
    assert not clipped.endswith("six s…")
    assert clipped == "One two three four five six…"
