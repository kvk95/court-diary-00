# app/whatsapp/models/session.py

from dataclasses import dataclass, field
from typing import Any


@dataclass
class CaseContext:
    case_id: str | None = None
    case_number: str | None = None


@dataclass
class WhatsAppSession:
    """
    Conversation state for one WhatsApp user.

    This is intentionally independent of the storage mechanism.

    Today:
        in-memory session_store

    Later:
        Redis / database
    """

    handler: str | None = None
    step: str | None = None

    context: CaseContext = field(
        default_factory=CaseContext
    )

    data: dict[str, Any] = field(
        default_factory=dict
    )

    search_results: list[dict[str, Any]] = field(
        default_factory=list
    )