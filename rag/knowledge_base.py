"""Knowledge base loader for local JSON content."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import List


@dataclass
class KnowledgeDocument:
    """A single knowledge document."""

    id: str
    title: str
    content: str
    tags: List[str]


class KnowledgeBase:
    """Load and expose knowledge documents from JSON."""

    def __init__(self, file_path: str) -> None:
        self.file_path = Path(file_path)
        self.documents = self._load_documents()

    def _load_documents(self) -> List[KnowledgeDocument]:
        if not self.file_path.exists():
            raise FileNotFoundError(f"Knowledge base not found: {self.file_path}")

        raw_items = json.loads(self.file_path.read_text(encoding="utf-8"))
        docs: List[KnowledgeDocument] = []

        for item in raw_items:
            docs.append(
                KnowledgeDocument(
                    id=str(item["id"]),
                    title=str(item["title"]),
                    content=str(item["content"]),
                    tags=[str(tag) for tag in item.get("tags", [])],
                )
            )
        return docs
