"""Simple in-memory event store for recent API activity.

This module is intentionally lightweight and process-local. It is
sufficient for driving the Dashboard "Recent Activity" panel and
short-lived observability during development.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Deque, Dict, Iterable, List, Literal, Optional


EventCategory = Literal[
    "query",
    "fusion",
    "connector",
    "cache",
    "system",
]


@dataclass
class Event:
    """Represents a single activity event.

    Attributes:
        timestamp: UTC ISO 8601 timestamp.
        category: High-level category (query, fusion, connector, cache, system).
        type: Short type identifier, e.g. "query_executed".
        message: Human-readable summary.
        metadata: Optional structured data for the frontend.
    """

    timestamp: str
    category: EventCategory
    type: str
    message: str
    metadata: Dict[str, Any]


class EventStore:
    """Bounded in-memory event store with FIFO eviction."""

    def __init__(self, max_events: int = 500) -> None:
        self._events: Deque[Event] = deque(maxlen=max_events)

    def add_event(
        self,
        *,
        category: EventCategory,
        type: str,
        message: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        event = Event(
            timestamp=now,
            category=category,
            type=type,
            message=message,
            metadata=metadata or {},
        )
        self._events.appendleft(event)

    def recent(self, limit: int = 50, category: Optional[EventCategory] = None) -> List[Dict[str, Any]]:
        """Return the most recent events as plain dictionaries.

        Args:
            limit: Maximum number of events to return.
            category: Optional category filter.
        """

        events: Iterable[Event]
        if category is not None:
            events = (e for e in self._events if e.category == category)
        else:
            events = iter(self._events)

        result: List[Dict[str, Any]] = []
        for event in events:
            result.append(asdict(event))
            if len(result) >= limit:
                break
        return result


# Global singleton event store used across the API
activity_events = EventStore()
