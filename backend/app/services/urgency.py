"""Separate rule-based urgency detection engine.

Intentionally decoupled from the ML category classifier so safety-critical
hazards (gas leaks, electrical sparks, active flooding, security breaches)
are flagged reliably regardless of complaint category.
"""
from __future__ import annotations

import re
from typing import List, Tuple

from app.models.complaint import UrgencyLevel


_CRITICAL_RULES: list[tuple[str, str]] = [
    (r"\b(gas leak|smell of gas|lpg leak|gas smell|carbon monoxide|gas cylinder leaking)\b", "Gas or toxic fume hazard detected"),
    (r"\b(fire|smoke coming|burning smell|short circuit|electric shock|sparks?|live wire|exposed wire|electrocution)\b", "Electrical fire or shock hazard"),
    (r"\b(flooding|burst pipe|main pipe burst|heavy water leak|ceiling collapsing|structural crack|falling concrete)\b", "Severe structural or water damage emergency"),
    (r"\b(break[- ]?in|intruder|trespasser|theft|robbery|assault|emergency exit blocked)\b", "Immediate security or safety threat"),
]

_HIGH_RULES: list[tuple[str, str]] = [
    (r"\b(water leak|leaking pipe|pipe leak|pipe.{0,18}leaking|leaking.{0,18}soaking|seepage|overflowing|sewage|drain backup|soaked|soaking|wet wall|dripping ceiling)\b", "Active water leakage or sanitation risk"),
    (r"\b(power outage|no electricity|tripping breaker|mcb tripping|flickering violently|burnt outlet|socket melting)\b", "Major electrical disruption or fault"),
    (r"\b(gate broken|main door lock broken|cctv down|lock jammed|access card failed|security light out|stranger)\b", "Security access or surveillance compromise"),
    (r"\b(no ac in heat|refrigerator dead|fridge not cooling|heater broken|lift stuck|elevator stuck|stuck inside)\b", "Essential building service outage"),
    (r"\b(urgent|emergency|immediately|asap|right now|dangerous|hazard)\b", "Resident reported urgent/hazardous condition"),
]

_LOW_RULES: list[tuple[str, str]] = [
    (r"\b(minor|cosmetic|small scratch|squeak|slightly loose|paint chip|touch[- ]?up|suggestion|routine|dusty)\b", "Routine or cosmetic maintenance item"),
]


def detect_urgency(title: str, description: str) -> Tuple[UrgencyLevel, List[str]]:
    """Evaluate complaint text against tiered safety/urgency rules."""
    text = f"{title} {description}".lower()
    reasons: List[str] = []

    for pattern, reason in _CRITICAL_RULES:
        if re.search(pattern, text):
            reasons.append(reason)
    if reasons:
        return UrgencyLevel.CRITICAL, reasons

    for pattern, reason in _HIGH_RULES:
        if re.search(pattern, text):
            reasons.append(reason)
    if reasons:
        return UrgencyLevel.HIGH, reasons

    for pattern, reason in _LOW_RULES:
        if re.search(pattern, text):
            reasons.append(reason)
    if reasons:
        return UrgencyLevel.LOW, reasons

    return UrgencyLevel.MEDIUM, ["Standard maintenance priority (no emergency hazard indicators)"]
