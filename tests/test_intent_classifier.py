"""Unit tests for intent classification."""

from agent.intent_classifier import Intent, IntentClassifier
from config.providers import MockLLMClient


def test_classifier_detects_greeting() -> None:
    classifier = IntentClassifier(MockLLMClient())
    result = classifier.classify("Hi there")
    assert result.intent == Intent.GREETING


def test_classifier_detects_high_intent() -> None:
    classifier = IntentClassifier(MockLLMClient())
    result = classifier.classify("I want to buy this product")
    assert result.intent == Intent.HIGH_INTENT_LEAD


def test_classifier_treats_pricing_question_as_inquiry() -> None:
    classifier = IntentClassifier(MockLLMClient())
    result = classifier.classify("What is your pricing?")
    assert result.intent == Intent.PRODUCT_INQUIRY
