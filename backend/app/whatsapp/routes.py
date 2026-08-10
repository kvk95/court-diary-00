# app/whatsapp/routes.py

from app.whatsapp.router import Router

from app.whatsapp.handlers.note import AddNoteHandler

from app.whatsapp.ui.ids import (
    MenuId,
    NoteId,
)

from app.whatsapp.ui.menus import Menus


def register_routes() -> None:

    # ─────────────────────────────────────────────
    # Main Menu
    # ─────────────────────────────────────────────

    Router.register(
        MenuId.CASES,
        Menus.cases,
    )

    Router.register(
        MenuId.HEARINGS,
        Menus.hearings,
    )

    # ─────────────────────────────────────────────
    # Add Note
    # ─────────────────────────────────────────────

    Router.register(
        NoteId.ADD,
        AddNoteHandler(),
    )