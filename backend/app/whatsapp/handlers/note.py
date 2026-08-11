# app/whatsapp/handlers/note.py

from __future__ import annotations

from typing import Any

from app.dtos.cases_dto import CaseNoteCreate
from app.services.cases_service import CasesService

from app.whatsapp.flows.add_note import AddNoteSteps
from app.whatsapp.handlers.base import BaseHandler
from app.whatsapp.models.response import ResponseType, WhatsAppResponse
from app.whatsapp.models.session import WhatsAppSession
from app.whatsapp.session_store import (
    clear,
    set,
    set_search_results,
    pick_search_result,
)

from app.whatsapp.ui.builder import UI
from app.whatsapp.ui.ids import ConfirmId, NoteId
from app.whatsapp.ui.navigation import Navigation

from app.whatsapp.formatter import (
    format_case_search_results,
    format_note_confirmation,
    format_note_created,
)

import logging

logger = logging.getLogger(__name__)


class AddNoteHandler(BaseHandler):

    SEARCH = "search"
    PICK_CASE = "pick_case"
    NOTE_TEXT = "note_text"
    CONFIRM = "confirm"

    async def start(
        self,
        phone: str,
        **kwargs: Any,
    ) -> WhatsAppResponse:

        session = WhatsAppSession(
            handler=NoteId.ADD,
            step=self.SEARCH,
            data={},
        )

        set(phone, session)

        return UI.buttons(
            text=(
                "📝 Add Note\n\n"
                "🔍 Enter case number or party name"
            ),
            buttons=Navigation.menu_cancel(),
        )

    async def handle(
        self,
        phone: str,
        message: str,
        session: WhatsAppSession,
        **kwargs: Any,
    ) -> WhatsAppResponse:

        cases_service: CasesService = kwargs["cases_service"]

        step = session.step
        data = session.data

        logger.info(
            "ADD_NOTE step=%s message=%s data=%s",
            step,
            message,
            data,
        )

        if step == self.SEARCH:

            query = message.strip()

            if not query:
                return UI.text(
                    "❌ Please enter a case number or party name"
                )

            results = await cases_service.list_cases_for_quick_hearing(
                search=query,
                limit=8,
            )

            if not results:
                return UI.text(
                    "🔍 No cases found. Try a different search term."
                )

            set_search_results(
                phone,
                [
                    {
                        "case_id": c.case_id,
                        "case_number": c.case_number,
                        "label": (
                            f"{c.case_number} — "
                            f"{c.petitioner} vs {c.respondent}"
                        ),
                    }
                    for c in results
                ],
            )

            session.step = self.PICK_CASE

            return format_case_search_results(results)

        if step == self.PICK_CASE:

            picked = pick_search_result(
                phone,
                message,
            )

            if not picked:

                total = len(session.search_results)

                return UI.text(
                    f"❌ Enter a number between 1 and {total}"
                )

            data["case_id"] = picked["case_id"]
            data["case_number"] = picked["case_number"]

            session.step = self.NOTE_TEXT

            return UI.buttons(
                text=(
                    f"📁 *{picked['case_number']}*\n\n"
                    "📝 Type your note"
                ),
                buttons=Navigation.menu_cancel(),
            )

        if step == self.NOTE_TEXT:

            note_text = message.strip()

            if not note_text:
                return UI.text(
                    "❌ Note cannot be empty"
                )

            if len(note_text) > 2000:
                return UI.text(
                    f"❌ Note too long ({len(note_text)} chars). "
                    "Keep it under 2000 characters."
                )

            data["note_text"] = note_text

            session.step = self.CONFIRM

            return format_note_confirmation(
                data["case_number"],
                note_text,
            )

        if step == AddNoteSteps.CONFIRM:

            logger.info("CONFIRM message=%s", message)

            if message == ConfirmId.NO:
                clear(phone)

                return WhatsAppResponse(
                    response_type=ResponseType.BUTTONS,
                    text="❌ Note cancelled.",
                    buttons=[
                        Navigation.menu(),
                    ],
                )

            if message != ConfirmId.YES:
                return WhatsAppResponse(
                    response_type=ResponseType.TEXT,
                    text="Please choose ✅ Yes or ❌ No.",
                    buttons=Navigation.confirm(),
                )

            payload = CaseNoteCreate(
                case_id=data["case_id"],
                note_text=data["note_text"],
                private_ind=False,
            )

            await cases_service.case_notes_add(payload=payload)

            case_number = data["case_number"]

            clear(phone)

            return format_note_created(case_number)

        clear(phone)

        return UI.text(
            "❌ Something went wrong.\n\n"
            "Type MENU to restart."
        )