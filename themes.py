"""Keyword-based review theme classification."""

import json
import re
from pathlib import Path


RULES_PATH = Path(__file__).with_name("theme_rules.json")
with RULES_PATH.open(encoding="utf-8") as rules_file:
    RULES = json.load(rules_file)


def _contains_term(text: str, term: str) -> bool:
    escaped_term = re.escape(term).replace(r"\ ", r"\s+")
    pattern = r"(?<!\w)" + escaped_term + r"(?!\w)"
    return re.search(pattern, text) is not None


def classify_review(review_text: str) -> str:
    """Return the first matching complaint theme, or ``none``."""
    if not isinstance(review_text, str):
        return "none"

    text = review_text.casefold()
    has_complaint = any(
        _contains_term(text, term) for term in RULES["complaint_terms"]
    )
    if not has_complaint:
        return "none"

    for theme, terms in RULES["themes"].items():
        if any(_contains_term(text, term) for term in terms):
            return theme
    return "other"