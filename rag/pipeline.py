"""RAG pipeline that retrieves context and asks the configured LLM."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from config.providers import LLMClient
from rag.knowledge_base import KnowledgeBase
from rag.retriever import KeywordRetriever


class RAGPipeline:
    """Simple local RAG pipeline for product inquiry handling."""

    def __init__(self, knowledge_base_path: str, llm_client: LLMClient) -> None:
        self.knowledge_base = KnowledgeBase(knowledge_base_path)
        self.retriever = KeywordRetriever(self.knowledge_base)
        self.llm_client = llm_client

    def answer_query(self, query: str) -> Tuple[str, List[Dict[str, Any]]]:
        """Retrieve context docs and generate a grounded response."""
        retrieved = self.retriever.retrieve(query, top_k=3)
        context_docs: List[Dict[str, Any]] = [
            {
                "id": item.document.id,
                "title": item.document.title,
                "content": item.document.content,
                "score": item.score,
            }
            for item in retrieved
        ]

        if not context_docs:
            return (
                "I couldn't find a direct match in the local knowledge base. "
                "Please share what specific feature or use-case you're interested in.",
                [],
            )

        context_text = "\n\n".join(
            [f"{doc['title']}: {doc['content']}" for doc in context_docs]
        )

        system_prompt = (
            "You are a product assistant. Use ONLY the provided context to answer. "
            "If context is insufficient, say so clearly and ask a follow-up question."
        )
        user_prompt = f"Context:\n{context_text}\n\nUser question:\n{query}"
        response = self.llm_client.generate(system_prompt, user_prompt)
        return response, context_docs
