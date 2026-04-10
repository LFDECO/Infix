"""JSON helper functions."""

from __future__ import annotations

import json
import re
from typing import Any, Dict


def safe_load_json(text: str) -> Dict[str, Any]:
    """Best-effort JSON object parsing from model output."""
    text = text.strip()
    if not text:
        return {}

    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        return {}

    try:
        data = json.loads(match.group(0))
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}
