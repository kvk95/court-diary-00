# app\whatsapp\ui\response.py

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class ResponseType(str, Enum):
    TEXT = "text"
    BUTTONS = "buttons"
    LIST = "list"


@dataclass
class Button:
    id: str
    title: str


@dataclass
class ListRow:
    id: str
    title: str
    description: str = ""


@dataclass
class ListSection:
    title: str
    rows: List[ListRow]


@dataclass
class WhatsAppResponse:
    response_type: ResponseType
    text: str

    buttons: Optional[List[Button]] = field(default_factory=list)

    button_text: str = "Choose"

    sections: Optional[List[ListSection]] = field(default_factory=list)