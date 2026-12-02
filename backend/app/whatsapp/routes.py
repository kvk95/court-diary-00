# app/whatsapp/routes.py

import logging

from app.whatsapp.handlers.static_menu_handler import StaticMenuHandler
from app.whatsapp.router import Router
from app.whatsapp.handlers.case_search import CaseSearchHandler
from app.whatsapp.handlers.note import AddNoteHandler
from app.whatsapp.ui.ids import CaseId, MenuId, NoteId
from app.whatsapp.ui.menus import Menus

logger = logging.getLogger(__name__)


def register_routes() -> None:

    # Main Menu
    Router.register(
        MenuId.CASES,
        StaticMenuHandler(Menus.cases),
    )

    Router.register(
        CaseId.SEARCH,
        CaseSearchHandler(),
    )

    Router.register(
        MenuId.HEARINGS,
        StaticMenuHandler(Menus.hearings),
    )

    Router.register(
        MenuId.NOTES,
        StaticMenuHandler(Menus.notes),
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