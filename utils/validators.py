"""Validation and extraction helpers."""

from __future__ import annotations

import re
from typing import Dict, Optional, Tuple


EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

SUPPORTED_PLATFORMS = {
    "youtube",
    "instagram",
    "tiktok",
    "facebook",
    "whatsapp",
    "linkedin",
    "website",
}


def is_valid_email(email: str) -> bool:
    """Check if the provided string is a valid email format."""
    return bool(EMAIL_REGEX.match(email.strip()))


def _normalize_mailto_markdown(text: str) -> str:
    """Convert markdown mailto links to plain text for easier extraction."""
    return re.sub(r"\[([^\]]+)\]\(mailto:[^)]+\)", r"\1", text)


def extract_fields_from_text(text: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Extract lead fields from comma-separated text like: name,email,platform."""
    normalized = _normalize_mailto_markdown(text)
    if "," not in normalized:
        return None, None, None

    parts = [p.strip() for p in normalized.split(",") if p.strip()]

    name: Optional[str] = None
    email: Optional[str] = None
    platform: Optional[str] = None

    for part in parts:
        if "@" in part:
            email_match = re.search(r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", part)
            if email_match:
                email = email_match.group(1)
        elif part.lower() in SUPPORTED_PLATFORMS:
            platform = part
        elif name is None:
            name = part

    return name, email, platform


def extract_lead_fields(message: str) -> Dict[str, str]:
    """Extract name/email/platform from a free-text message using light heuristics."""
    result = {"name": "", "email": "", "platform": ""}
    text = _normalize_mailto_markdown(message.strip())
    lower = text.lower()

    comma_name, comma_email, comma_platform = extract_fields_from_text(text)
    if comma_name:
        result["name"] = comma_name.strip().title()
    if comma_email:
        result["email"] = comma_email.strip()
    if comma_platform:
        result["platform"] = comma_platform.strip().title()

    email_match = re.search(r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", text)
    if email_match and not result["email"]:
        result["email"] = email_match.group(1)

    platform_patterns = [
        r"platform\s*[:=-]\s*([A-Za-z0-9_\- ]+)",
        r"from\s+(instagram|facebook|whatsapp|linkedin|website)",
        r"via\s+(instagram|facebook|whatsapp|linkedin|website)",
    ]
    for pattern in platform_patterns:
        match = re.search(pattern, lower)
        if match and not result["platform"]:
            result["platform"] = match.group(1).strip().title()
            break

    name_patterns = [
        r"name\s*[:=-]\s*([A-Za-z ]{2,50})",
        r"i am\s+([A-Za-z ]{2,50})",
        r"this is\s+([A-Za-z ]{2,50})",
        r"myself\s+([A-Za-z ]{2,50})",
    ]
    for pattern in name_patterns:
        match = re.search(pattern, lower)
        if match and not result["name"]:
            result["name"] = match.group(1).strip().title()
            break

    return result
