# app/whatsapp/handlers/static_menu_handler.py

from __future__ import annotations

from typing import Any, Callable

from app.whatsapp.handlers.base import BaseHandler
from app.whatsapp.models.response import WhatsAppResponse


class StaticMenuHandler(BaseHandler):

    def __init__(
        self,
        menu_factory: Callable[[], WhatsAppResponse],
    ) -> None:
        self.menu_factory = menu_factory

    async def start(
        self,
        phone: str,
        **kwargs: Any,
    ) -> WhatsAppResponse:
        return self.menu_factory()

    async def handle(
        self,
        phone: str,
        message: str,
        session,
        **kwargs: Any,
    ) -> WhatsAppResponse:
        return self.menu_factory()