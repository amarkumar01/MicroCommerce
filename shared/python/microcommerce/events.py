from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class EventEnvelope:
    event_id: str
    event_type: str
    event_version: str
    source: str
    correlation_id: str
    occurred_at: str
    data: dict[str, Any]

    @classmethod
    def new(cls, event_type: str, source: str, data: dict[str, Any], correlation_id: str | None = None) -> EventEnvelope:
        return cls(
            event_id=str(uuid4()),
            event_type=event_type,
            event_version="1.0",
            source=source,
            correlation_id=correlation_id or str(uuid4()),
            occurred_at=utc_now().isoformat(),
            data=data,
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


Handler = Callable[[EventEnvelope], None]


class EventBus:
    def __init__(self) -> None:
        self.events: list[EventEnvelope] = []
        self.dead_letters: list[dict[str, Any]] = []
        self._handlers: dict[str, list[Handler]] = {}
        self._processed_ids: set[str] = set()

    def subscribe(self, event_type: str, handler: Handler) -> None:
        self._handlers.setdefault(event_type, []).append(handler)

    def publish(self, envelope: EventEnvelope, retries: int = 2) -> None:
        self.events.append(envelope)
        for handler in self._handlers.get(envelope.event_type, []):
            self._deliver(envelope, handler, retries)

    def _deliver(self, envelope: EventEnvelope, handler: Handler, retries: int) -> None:
        if envelope.event_id in self._processed_ids:
            return
        last_error = ""
        for _attempt in range(retries + 1):
            try:
                handler(envelope)
                self._processed_ids.add(envelope.event_id)
                return
            except Exception as exc:  # pragma: no cover - defensive consumer boundary
                last_error = str(exc)
        self.dead_letters.append({"event": envelope.to_dict(), "error": last_error})
