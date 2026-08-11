# app/whatsapp/routes.py

import logging

from app.whatsapp.router import Router
from app.whatsapp.handlers.note import AddNoteHandler
from app.whatsapp.ui.ids import MenuId, NoteId
from app.whatsapp.ui.menus import Menus

logger = logging.getLogger(__name__)


def register_routes() -> None:

    # Main Menu
    Router.register(
        MenuId.CASES,
        Menus.cases,
    )

    Router.register(
        MenuId.HEARINGS,
        Menus.hearings,
    )

    # Add Note
    Router.register(
        NoteId.ADD,
        AddNoteHandler(),
    )

    logger.info(
        "WhatsApp routes registered: %s",
        list(Router.routes().keys()),
    )