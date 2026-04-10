"""LLM provider abstraction layer with OpenAI, Gemini, Claude, and mock support."""

from __future__ import annotations

import os
import re
from abc import ABC, abstractmethod

from config.settings import AppConfig


class LLMClient(ABC):
    """Abstract LLM client interface."""

    @abstractmethod
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a text response for a system and user prompt."""


class MockLLMClient(LLMClient):
    """Deterministic offline fallback LLM for local development and tests."""

    @staticmethod
    def _extract_user_message(user_prompt: str) -> str:
        """Extract only current user message from classifier prompt payload."""
        match = re.search(r"user message:\s*(.+?)(?:\nreturn json now\.|$)", user_prompt, flags=re.IGNORECASE | re.DOTALL)
        if match:
            return match.group(1).strip()
        return user_prompt.strip()

    @staticmethod
    def _extract_context(user_prompt: str) -> str:
        """Extract RAG context block from the prompt payload."""
        match = re.search(r"Context:\s*(.+?)(?:\n\s*User question:|$)", user_prompt, flags=re.IGNORECASE | re.DOTALL)
        if match:
            return match.group(1).strip()
        return ""

    @staticmethod
    def _extract_user_question(user_prompt: str) -> str:
        """Extract user question from the prompt payload."""
        match = re.search(r"User question:\s*(.+)$", user_prompt, flags=re.IGNORECASE | re.DOTALL)
        if match:
            return match.group(1).strip()
        return ""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        prompt = (system_prompt + "\n" + user_prompt).lower()
        if "json" in prompt and "intent" in prompt:
            message = self._extract_user_message(user_prompt).lower()

            explicit_high_intent_patterns = [
                r"\bi want to sign up\b",
                r"\bi want to try\b",
                r"\bi want to buy\b",
                r"\bget me started\b",
                r"\bstart my trial\b",
                r"\bsign me up\b",
            ]
            if any(re.search(pattern, message) for pattern in explicit_high_intent_patterns):
                return '{"intent": "high_intent", "confidence": 0.9, "reasoning": "Explicit purchase/signup intent detected."}'

            if re.search(r"\b(hi|hello|hey)\b", message):
                return '{"intent": "greeting", "confidence": 0.9, "reasoning": "Detected greeting keywords."}'

            return '{"intent": "inquiry", "confidence": 0.82, "reasoning": "Product/pricing/features/policies question detected."}'

        if "context" in prompt:
            context = self._extract_context(user_prompt)
            question = self._extract_user_question(user_prompt).lower()

            if not context:
                return "Based on our knowledge base, I don't have enough context to answer that yet."

            context_lines = [line.strip() for line in context.splitlines() if line.strip()]
            joined_context = " ".join(context_lines)

            pricing_keywords = ["price", "pricing", "cost", "plan", "package", "tier"]
            policy_keywords = ["policy", "refund", "support", "help"]

            if any(keyword in question for keyword in pricing_keywords):
                return f"Based on our knowledge base, here are the pricing details: {joined_context}"

            if any(keyword in question for keyword in policy_keywords):
                return f"Based on our knowledge base, here are the policy details: {joined_context}"

            return f"Based on our knowledge base, here's what I found: {joined_context}"

        return "I can help with product details and lead onboarding."


class LangChainLLMClient(LLMClient):
    """LangChain-backed provider adapter for real LLM endpoints."""

    def __init__(self, chat_model) -> None:
        self.chat_model = chat_model

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        response = self.chat_model.invoke(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]
        )
        return getattr(response, "content", str(response))


def _build_openai(model_name: str, temperature: float) -> LLMClient:
    from langchain_openai import ChatOpenAI

    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("OPENAI_API_KEY is required for provider=openai")
    return LangChainLLMClient(ChatOpenAI(model=model_name, temperature=temperature))


def _build_gemini(model_name: str, temperature: float) -> LLMClient:
    from langchain_google_genai import ChatGoogleGenerativeAI

    if not os.getenv("GOOGLE_API_KEY"):
        raise ValueError("GOOGLE_API_KEY is required for provider=gemini")
    return LangChainLLMClient(
        ChatGoogleGenerativeAI(model=model_name, temperature=temperature)
    )


def _build_claude(model_name: str, temperature: float) -> LLMClient:
    from langchain_anthropic import ChatAnthropic

    if not os.getenv("ANTHROPIC_API_KEY"):
        raise ValueError("ANTHROPIC_API_KEY is required for provider=claude")
    return LangChainLLMClient(ChatAnthropic(model=model_name, temperature=temperature))


def build_llm_client(config: AppConfig) -> LLMClient:
    """Return an LLM client based on selected provider."""
    provider = config.provider.lower().strip()
    if provider == "openai":
        return _build_openai(config.model_name, config.temperature)
    if provider == "gemini":
        return _build_gemini(config.model_name, config.temperature)
    if provider == "claude":
        return _build_claude(config.model_name, config.temperature)
    return MockLLMClient()
