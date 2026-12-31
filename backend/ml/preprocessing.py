"""Text preprocessing and normalization utilities shared by training and inference."""
from __future__ import annotations

import re

# Lightweight domain-aware contraction expansion
_CONTRACTIONS = {
    "isn't": "is not",
    "aren't": "are not",
    "wasn't": "was not",
    "weren't": "were not",
    "don't": "do not",
    "doesn't": "does not",
    "didn't": "did not",
    "can't": "cannot",
    "couldn't": "could not",
    "won't": "will not",
    "wouldn't": "would not",
    "it's": "it is",
    "that's": "that is",
    "there's": "there is",
    "i'm": "i am",
    "we've": "we have",
    "hasn't": "has not",
    "haven't": "have not",
}

_UNIT_CODE_RE = re.compile(r"\b(?:apt|unit|flat|room|block|floor)\s*[-#:]?\s*[a-z]?\d+[a-z]?\b", re.IGNORECASE)
_NON_ALPHA_RE = re.compile(r"[^a-z\s]")
_MULTI_SPACE_RE = re.compile(r"\s+")


def clean_text(text: str) -> str:
    """Normalize raw complaint text for TF-IDF feature extraction.

    Steps:
    1. Lowercase and expand common contractions.
    2. Remove unit/block identifiers so the model does not overfit to room numbers.
    3. Strip punctuation, digits, and special characters.
    4. Collapse repeated whitespace.
    """
    if not text:
        return ""
    value = text.lower().strip()
    for contraction, expanded in _CONTRACTIONS.items():
        value = re.sub(rf"\b{re.escape(contraction)}\b", expanded, value)
    value = _UNIT_CODE_RE.sub(" ", value)
    value = _NON_ALPHA_RE.sub(" ", value)
    value = _MULTI_SPACE_RE.sub(" ", value).strip()
    return value
