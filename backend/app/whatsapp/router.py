# app/whatsapp/router.py

from __future__ import annotations

import logging
from typing import Any


logger = logging.getLogger(__name__)


class Router:

    _routes: dict[str, Any] = {}

    @classmethod
    def register(
        cls,
        route_id: str,
        handler: Any,
    ) -> None:
        if route_id in cls._routes:
            logger.warning(
                "Replacing WhatsApp route: %s",
                route_id,
            )

        cls._routes[route_id] = handler

        logger.debug(
            "WhatsApp route registered: %s -> %s",
            route_id,
            handler.__class__.__name__
            if not callable(handler)
            else getattr(handler, "__name__", str(handler)),
        )

    @classmethod
    def resolve(
        cls,
        route_id: str | None,
    ) -> Any | None:

        if not route_id:
            return None

        return cls._routes.get(route_id)

    @classmethod
    def has(
        cls,
        route_id: str | None,
    ) -> bool:

        if not route_id:
            return False

        return route_id in cls._routes

    @classmethod
    def clear(cls) -> None:
        cls._routes.clear()

    @classmethod
    def routes(cls) -> dict[str, Any]:
        return dict(cls._routes)

from app.whatsapp.router import Router

from app.whatsapp.handlers.note import AddNoteHandler
from app.whatsapp.ui.ids import NoteId


def register_routes() -> None:

    Router.register(
        NoteId.ADD,
        AddNoteHandler(),
    )