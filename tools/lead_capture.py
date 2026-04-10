"""Lead capture tool module."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List
from uuid import uuid4

from utils.validators import is_valid_email


@dataclass
class LeadRecord:
    """Stored representation of captured lead details."""

    lead_id: str
    name: str
    email: str
    platform: str
    created_at: str


class LeadCaptureTool:
    """Lead capture tool that validates and stores lead records in a JSON file."""

    def __init__(self, storage_path: str | None = None) -> None:
        root = Path(__file__).resolve().parent.parent
        default_path = root / "data" / "captured_leads.json"
        self.storage_path = Path(storage_path) if storage_path else default_path
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.leads: List[LeadRecord] = self._load_existing_leads()

    def _load_existing_leads(self) -> List[LeadRecord]:
        if not self.storage_path.exists():
            return []

        try:
            payload = json.loads(self.storage_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []

        if not isinstance(payload, list):
            return []

        leads: List[LeadRecord] = []
        for item in payload:
            try:
                leads.append(
                    LeadRecord(
                        lead_id=str(item["lead_id"]),
                        name=str(item["name"]),
                        email=str(item["email"]),
                        platform=str(item["platform"]),
                        created_at=str(item["created_at"]),
                    )
                )
            except KeyError:
                continue
        return leads

    def _save_leads(self) -> None:
        payload = [asdict(lead) for lead in self.leads]
        self.storage_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def execute(self, name: str, email: str, platform: str) -> Dict[str, str]:
        """Capture lead data after required fields are collected."""
        if not name.strip():
            raise ValueError("name is required")
        if not is_valid_email(email):
            raise ValueError("email is invalid")
        if not platform.strip():
            raise ValueError("platform is required")

        lead = LeadRecord(
            lead_id=str(uuid4()),
            name=name.strip(),
            email=email.strip().lower(),
            platform=platform.strip(),
            created_at=datetime.utcnow().isoformat() + "Z",
        )
        self.leads.append(lead)
        self._save_leads()
        return {
            "lead_id": lead.lead_id,
            "name": lead.name,
            "email": lead.email,
            "platform": lead.platform,
            "created_at": lead.created_at,
        }
