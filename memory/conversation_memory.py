"""Conversation memory and lead-state storage."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime
from typing import Deque, Dict, List


@dataclass
class Turn:
    """A single conversation turn."""

    role: str
    content: str
    timestamp: str


class AgentMemory:
    """Holds chat history, current intent, and lead collection fields."""

    def __init__(self, max_turns: int = 6) -> None:
        self.turns: Deque[Turn] = deque(maxlen=max_turns)
        self.current_intent: str = "product_inquiry"
        self.lead_fields: Dict[str, str] = {
            "name": "",
            "email": "",
            "platform": "",
        }
        self.lead_captured: bool = False

    def add_turn(self, role: str, content: str) -> None:
        """Store a conversation turn in bounded memory."""
        self.turns.append(
            Turn(role=role, content=content, timestamp=datetime.utcnow().isoformat() + "Z")
        )

    def history_as_text(self, limit: int = 6) -> str:
        """Render latest turns to a compact text string for prompts."""
        selected = list(self.turns)[-limit:]
        return "\n".join(f"{item.role}: {item.content}" for item in selected)

    def update_lead_fields(self, updates: Dict[str, str]) -> None:
        """Merge extracted lead values into the tracked field dictionary."""
        for key in ["name", "email", "platform"]:
            value = updates.get(key, "").strip()
            if value and not self.lead_fields[key]:
                self.lead_fields[key] = value

    def missing_fields(self) -> List[str]:
        """Return missing lead field names in required order."""
        return [key for key, value in self.lead_fields.items() if not value]

    def is_lead_ready(self) -> bool:
        """True when all required lead fields are available."""
        return len(self.missing_fields()) == 0

    def is_lead_collection_in_progress(self) -> bool:
        """True when lead flow has started but not all fields are collected."""
        collected_any = any(bool(value) for value in self.lead_fields.values())
        return (
            (self.current_intent == "high_intent_lead" or collected_any)
            and not self.is_lead_ready()
            and not self.lead_captured
        )
