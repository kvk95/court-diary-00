# app/whatsapp/models/session.py

from dataclasses import dataclass, field
from typing import Any


@dataclass
class CaseContext:
    case_id: str | None = None
    case_number: str | None = None


@dataclass
class WhatsAppSession:
    """Conversation state with temporary dict-style compatibility for legacy flows."""

    handler: str | None = None
    step: str | None = None
    context: CaseContext = field(default_factory=CaseContext)
    data: dict[str, Any] = field(default_factory=dict)
    search_results: list[dict[str, Any]] = field(default_factory=list)
    # Legacy flow metadata (courts, page, records, total_pages, etc.).
    legacy_data: dict[str, Any] = field(default_factory=dict)

    def __getitem__(self, key: str) -> Any:
        if key in ("handler", "flow"):
            return self.handler
        if key == "step":
            return self.step
        if key == "data":
            return self.data
        if key == "search_results":
            return self.search_results
        if key in self.legacy_data:
            return self.legacy_data[key]
        raise KeyError(key)

    def __setitem__(self, key: str, value: Any) -> None:
        if key in ("handler", "flow"):
            self.handler = value
        elif key == "step":
            self.step = value
        elif key == "data":
            self.data = value
        elif key == "search_results":
            self.search_results = value
        else:
            self.legacy_data[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        try:
            return self[key]
        except KeyError:
            return default

    def update(self, values: dict[str, Any]) -> None:
        for key, value in values.items():
            self[key] = value
