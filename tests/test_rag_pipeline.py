"""Unit tests for RAG retrieval and responses."""

from pathlib import Path

from config.providers import MockLLMClient
from rag.pipeline import RAGPipeline


def test_rag_returns_context_for_pricing_query() -> None:
    kb_path = Path(__file__).resolve().parent.parent / "data" / "knowledge_base.json"
    pipeline = RAGPipeline(str(kb_path), MockLLMClient())

    answer, docs = pipeline.answer_query("Tell me about pricing plans")

    assert answer
    assert len(docs) >= 1
    assert any("Pricing" in doc["title"] or "Plans" in doc["title"] for doc in docs)
    assert "$29/month" in answer or "$79/month" in answer


def test_rag_handles_synonym_query_for_pricing() -> None:
    kb_path = Path(__file__).resolve().parent.parent / "data" / "knowledge_base.json"
    pipeline = RAGPipeline(str(kb_path), MockLLMClient())

    answer, docs = pipeline.answer_query("What is the cost of premium package?")

    assert answer
    assert len(docs) >= 1
    assert any(doc["title"] == "Pricing & Features" for doc in docs)
    assert "pricing details" in answer.lower() or "$79/month" in answer


def test_rag_returns_policy_details_for_support_query() -> None:
    kb_path = Path(__file__).resolve().parent.parent / "data" / "knowledge_base.json"
    pipeline = RAGPipeline(str(kb_path), MockLLMClient())

    answer, docs = pipeline.answer_query("what support do you provide?")

    assert answer
    assert len(docs) >= 1
    assert any(doc["title"] == "Policies" for doc in docs)
    assert "policy details" in answer.lower() or "24/7" in answer
