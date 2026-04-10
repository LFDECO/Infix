"""LLM-based intent classifier module with structured JSON output parsing."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from config.providers import LLMClient
from utils.json_utils import safe_load_json


class Intent(str, Enum):
    """Supported user intents."""

    GREETING = "greeting"
    PRODUCT_INQUIRY = "product_inquiry"
    HIGH_INTENT_LEAD = "high_intent_lead"


@dataclass
class IntentResult:
    """Structured intent classification output."""

    intent: Intent
    confidence: float
    reasoning: str


class IntentClassifier:
    """Classify user intent using an LLM with strict JSON response format."""

    def __init__(self, llm_client: LLMClient) -> None:
        self.llm_client = llm_client

    def classify(self, user_message: str, conversation_summary: str = "") -> IntentResult:
        """Classify text into one of the supported intents."""
        system_prompt = (
            "Classify the user message into one of the following intents:\n\n"
            "1. greeting → casual hello (hi, hello, hey)\n"
            "2. inquiry → asking about product, pricing, features, or policies\n"
            "3. high_intent → user explicitly wants to sign up, buy, or try the product\n\n"
            "IMPORTANT RULES:\n\n"
            "* Asking about pricing or features is NOT high_intent\n"
            "* Only classify as high_intent if the user clearly expresses intent to use or purchase the product\n\n"
            "Return output strictly in JSON format:\n"
            "{\n"
            '"intent": "greeting | inquiry | high_intent",\n'
            '"confidence": 0-1\n'
            "}"
        )
        user_prompt = (
            f"Conversation summary: {conversation_summary}\n"
            f"User message: {user_message}\n"
            "Return JSON now."
        )

        raw = self.llm_client.generate(system_prompt, user_prompt)
        parsed = safe_load_json(raw)

        if not parsed:
            return self._fallback(user_message)

        intent_text = str(parsed.get("intent", "")).strip().lower()
        confidence = float(parsed.get("confidence", 0.5))
        reasoning = str(parsed.get("reasoning", "No reasoning provided.")).strip()

        if intent_text == "inquiry":
            intent_text = Intent.PRODUCT_INQUIRY.value
        elif intent_text == "high_intent":
            intent_text = Intent.HIGH_INTENT_LEAD.value

        try:
            intent = Intent(intent_text)
        except ValueError:
            return self._fallback(user_message)

        return IntentResult(intent=intent, confidence=confidence, reasoning=reasoning)

    @staticmethod
    def _fallback(user_message: str) -> IntentResult:
        """Fallback keyword-based classifier when JSON parsing fails."""
        text = user_message.lower()
        if any(word in text for word in ["hello", "hi", "hey", "good morning", "good evening"]):
            return IntentResult(Intent.GREETING, 0.75, "Keyword fallback matched greeting terms.")

        explicit_high_intent_patterns = [
            r"\bi want to sign up\b",
            r"\bi want to try\b",
            r"\bi want to buy\b",
            r"\bget me started\b",
            r"\bstart my trial\b",
            r"\bsign me up\b",
        ]
        if any(re.search(pattern, text) for pattern in explicit_high_intent_patterns):
            return IntentResult(Intent.HIGH_INTENT_LEAD, 0.82, "Explicit purchase/signup intent detected.")

        if any(word in text for word in ["pricing", "price", "feature", "features", "policy", "policies", "plan"]):
            return IntentResult(Intent.PRODUCT_INQUIRY, 0.78, "Product/pricing/policy question detected.")

        return IntentResult(Intent.PRODUCT_INQUIRY, 0.65, "Defaulted to product inquiry.")
