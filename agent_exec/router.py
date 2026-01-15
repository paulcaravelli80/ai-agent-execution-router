from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Intent:
    """What the AI agent wants to do, with its own confidence in that reading."""

    name: str
    confidence: float
    params: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Route:
    action: str | None  # None means: send to the human queue
    reason: str = ""


class TaskRouter:
    """Maps an agent intent to an executable action, or to a human."""

    def __init__(self, routes: dict[str, str], required_params: dict[str, tuple[str, ...]],
                 min_confidence: float = 0.7) -> None:
        self._routes = routes
        self._required = required_params
        self._min_confidence = min_confidence

    def route(self, intent: Intent) -> Route:
        action = self._routes.get(intent.name)
        if action is None:
            return Route(None, f"no action for intent {intent.name}")
        if intent.confidence < self._min_confidence:
            return Route(None, f"confidence {intent.confidence:.2f} below {self._min_confidence:.2f}")
        missing = [p for p in self._required.get(action, ()) if p not in intent.params]
        if missing:
            return Route(None, f"missing parameters: {', '.join(missing)}")
        return Route(action)
