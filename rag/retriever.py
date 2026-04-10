"""Simple keyword retriever for local knowledge documents."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Set

from rag.knowledge_base import KnowledgeBase, KnowledgeDocument


@dataclass
class RetrievedDocument:
    """Retriever result with relevance score."""

    document: KnowledgeDocument
    score: int


class KeywordRetriever:
    """A deterministic retriever based on keyword overlap scoring."""

    SYNONYM_GROUPS: Dict[str, Set[str]] = {
        "pricing": {"pricing", "price", "cost", "rate", "fee", "fees", "charges", "subscription"},
        "plan": {"plan", "plans", "package", "packages", "tier", "tiers"},
        "basic": {"basic", "starter", "entry", "standard"},
        "pro": {"pro", "premium", "advanced", "professional"},
        "videos": {"video", "videos", "clips", "content"},
        "captions": {"caption", "captions", "subtitle", "subtitles", "transcript", "transcripts"},
        "refund": {"refund", "refunds", "reimbursement", "moneyback", "money", "back"},
        "support": {"support", "help", "assistance", "service"},
        "policy": {"policy", "policies", "terms", "rules"},
    }

    def __init__(self, knowledge_base: KnowledgeBase) -> None:
        self.knowledge_base = knowledge_base

    def retrieve(self, query: str, top_k: int = 3) -> List[RetrievedDocument]:
        query_tokens = self._expand_tokens(set(self._tokenize(query)))
        results: List[RetrievedDocument] = []

        for doc in self.knowledge_base.documents:
            haystack = " ".join([doc.title, doc.content, " ".join(doc.tags)])
            doc_tokens = self._expand_tokens(set(self._tokenize(haystack)))
            score = len(query_tokens.intersection(doc_tokens))
            if score > 0:
                results.append(RetrievedDocument(document=doc, score=score))

        results.sort(key=lambda item: item.score, reverse=True)
        return results[:top_k]

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return [tok for tok in re.findall(r"[a-zA-Z0-9]+", text.lower()) if len(tok) > 2]

    def _expand_tokens(self, tokens: Set[str]) -> Set[str]:
        """Expand token set with domain synonyms for better keyword recall."""
        expanded = set(tokens)
        for group in self.SYNONYM_GROUPS.values():
            if expanded.intersection(group):
                expanded.update(group)
        return expanded
