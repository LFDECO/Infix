"""Application settings and config loading utilities."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

from dotenv import load_dotenv

load_dotenv()


@dataclass
class AppConfig:
    """Container for runtime configuration."""

    provider: str = "mock"
    model_name: str = "mock-model-v1"
    temperature: float = 0.2
    knowledge_base_path: str = "data/knowledge_base.json"
    max_memory_turns: int = 6


class ConfigLoader:
    """Load configuration from JSON and environment variables."""

    @staticmethod
    def _project_root() -> Path:
        return Path(__file__).resolve().parent.parent

    @classmethod
    def load(cls) -> AppConfig:
        """Load app configuration with env vars overriding JSON defaults."""
        root = cls._project_root()
        config_path = root / "config" / "app_config.json"
        file_values: Dict[str, Any] = {}

        if config_path.exists():
            file_values = json.loads(config_path.read_text(encoding="utf-8"))

        provider = os.getenv("LLM_PROVIDER", file_values.get("provider", "mock")).lower()
        model_name = os.getenv("LLM_MODEL", file_values.get("model_name", "mock-model-v1"))
        temperature = float(os.getenv("LLM_TEMPERATURE", file_values.get("temperature", 0.2)))
        kb_path = os.getenv(
            "KNOWLEDGE_BASE_PATH", file_values.get("knowledge_base_path", "data/knowledge_base.json")
        )
        max_memory_turns = int(os.getenv("MAX_MEMORY_TURNS", file_values.get("max_memory_turns", 6)))

        return AppConfig(
            provider=provider,
            model_name=model_name,
            temperature=temperature,
            knowledge_base_path=str((root / kb_path).resolve()),
            max_memory_turns=max_memory_turns,
        )
