from __future__ import annotations

from datetime import datetime
from typing import Any

from src.config.settings import MEMORY_PATH
from src.utils.file_utils import load_json, save_json


class MemoryAgent:
    """Episodic event memory persisted as JSON."""

    def __init__(self, memory_path=MEMORY_PATH, max_events: int = 500) -> None:
        self.memory_path = memory_path
        self.max_events = max_events
        self.events: list[dict[str, Any]] = load_json(self.memory_path, [])

    def save_event(self, event_type: str, payload: dict[str, Any] | str) -> dict[str, Any]:
        event = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "type": event_type,
            "payload": payload,
        }
        self.events.append(event)
        self.events = self.events[-self.max_events :]
        save_json(self.memory_path, self.events)
        return event

    def recent_events(self, limit: int = 20) -> list[dict[str, Any]]:
        return self.events[-limit:]

    def clear(self) -> None:
        self.events = []
        save_json(self.memory_path, self.events)
