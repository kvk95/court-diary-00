# app/whatsapp/models/response.py

from dataclasses import dataclass, field
from enum import StrEnum


class ResponseType(StrEnum):
    TEXT = "text"
    BUTTONS = "buttons"
    LIST = "list"


@dataclass(frozen=True)
class Button:
    id: str
    title: str


@dataclass(frozen=True)
class ListRow:
    id: str
    title: str
    description: str | None = None


@dataclass(frozen=True)
class ListSection:
    title: str | None = None
    rows: list[ListRow] = field(default_factory=list)


@dataclass(frozen=True)
class WhatsAppResponse:
    response_type: ResponseType
    text: str

    # Used by BUTTONS
    buttons: list[Button] = field(default_factory=list)

    # Used by LIST
    button_text: str = "Choose"
    sections: list[ListSection] = field(default_factory=list)