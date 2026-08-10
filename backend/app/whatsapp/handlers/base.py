# app/whatsapp/handlers/base.py

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.whatsapp.models.response import WhatsAppResponse
from app.whatsapp.models.session import WhatsAppSession


class BaseHandler(ABC):

    @abstractmethod
    async def start(
        self,
        phone: str,
        **kwargs: Any,
    ) -> WhatsAppResponse:
        """
        Start this handler.
        """
        raise NotImplementedError

    @abstractmethod
    async def handle(
        self,
        phone: str,
        message: str,
        session: WhatsAppSession,
        **kwargs: Any,
    ) -> WhatsAppResponse:
        """
        Handle the next user message.
        """
        raise NotImplementedError