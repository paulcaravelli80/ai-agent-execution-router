from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Intent:
    """What the AI agent wants to do, with its own confidence in that reading."""

    name: str
    confidence: float
    params: dict[str, Any] = field(default_factory=dict)
