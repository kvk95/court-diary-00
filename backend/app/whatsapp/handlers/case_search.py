# app/whatsapp/handlers/case_search.py

from __future__ import annotations

from typing import Any

import logging

from app.services.cases_service import CasesService

from app.whatsapp.handlers.base import BaseHandler
from app.whatsapp.models.response import WhatsAppResponse
from app.whatsapp.models.session import WhatsAppSession

from app.whatsapp.session_store import clear, set

from app.whatsapp.ui.builder import UI
from app.whatsapp.ui.ids import CaseId, CaseSearchId
from app.whatsapp.ui.navigation import Navigation

logger = logging.getLogger(__name__)


class CaseSearchHandler(BaseHandler):

    QUERY = "query"
    RESULTS = "results"

    async def start(
        self,
        phone: str,
        **kwargs: Any,
    ) -> WhatsAppResponse:

        session = WhatsAppSession(
            handler=CaseId.SEARCH,
            step=self.QUERY,
            data={},
        )

        set(phone, session)

        logger.info(
            "CASE_SEARCH START phone=%s",
            phone,
        )

        return UI.buttons(
            text=(
                "🔍 *Search Case*\n\n"
                "Enter case number or party name"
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

        logger.info(
            "CASE_SEARCH step=%s message=%s",
            session.step,
            message,
        )

        if session.step == self.QUERY:
            return await self._search(
                phone=phone,
                message=message,
                session=session,
                cases_service=cases_service,
            )

        if session.step == self.RESULTS:
            return await self._select_case(
                phone=phone,
                message=message,
                session=session,
                cases_service=cases_service,
            )

        logger.error(
            "CASE_SEARCH invalid step=%s",
            session.step,
        )

        clear(phone)

        return UI.buttons(
            text="❌ Something went wrong.",
            buttons=[Navigation.menu()],
        )

    # ─────────────────────────────────────────────
    # Search
    # ─────────────────────────────────────────────

    async def _search(
        self,
        phone: str,
        message: str,
        session: WhatsAppSession,
        cases_service: CasesService,
    ) -> WhatsAppResponse:

        query = message.strip()

        if not query:
            return UI.buttons(
                text="❌ Please enter a case number or party name.",
                buttons=Navigation.menu_cancel(),
            )

        results = await cases_service.list_cases_for_quick_hearing(
            search=query,
            limit=8,
        )

        logger.info(
            "CASE_SEARCH query=%s results=%s",
            query,
            len(results),
        )

        if not results:
            return UI.buttons(
                text=(
                    "🔍 *No cases found*\n\n"
                    "Try a different case number or party name."
                ),
                buttons=Navigation.menu_cancel(),
            )

        session.step = self.RESULTS

        # Store the result information in the typed session.
        session.search_results = [
            {
                "case_id": c.case_id,
                "case_number": c.case_number,
            }
            for c in results
        ]

        rows = [
            UI.row(
                row_id=f"{CaseSearchId.RESULT_PREFIX}{c.case_id}",
                title=c.case_number,
                description=(
                    f"{c.petitioner} vs {c.respondent}"
                ),
            )
            for c in results
        ]

        section = UI.section(
            title="Cases",
            rows=rows,
        )

        return UI.list(
            text=(
                "🔍 *Search Results*\n\n"
                f"Found {len(results)} "
                f"{'case' if len(results) == 1 else 'cases'} "
                f"for *{query}*"
            ),
            button_text="View Cases",
            sections=[section],
        )

    # ─────────────────────────────────────────────
    # Select Case
    # ─────────────────────────────────────────────

    async def _select_case(
        self,
        phone: str,
        message: str,
        session: WhatsAppSession,
        cases_service: CasesService,
    ) -> WhatsAppResponse:

        prefix = CaseSearchId.RESULT_PREFIX

        if not message.startswith(prefix):
            return UI.buttons(
                text="❌ Please select a case from the list.",
                buttons=Navigation.menu_cancel(),
            )

        case_id = message[len(prefix):]

        if not case_id:
            return UI.buttons(
                text="❌ Invalid case selection.",
                buttons=Navigation.menu_cancel(),
            )

        logger.info(
            "CASE_SEARCH selected case_id=%s",
            case_id,
        )

        case = await cases_service.cases_get_by_id(
            case_id=case_id,
        )

        if not case:
            return UI.buttons(
                text="❌ Case could not be found.",
                buttons=Navigation.menu_cancel(),
            )

        session.context.case_id = case.case_id
        session.context.case_number = case.case_number

        clear(phone)

        return self._format_case_detail(case)

    # ─────────────────────────────────────────────
    # Case Detail
    # ─────────────────────────────────────────────

    def _format_case_detail(
        self,
        case,
    ) -> WhatsAppResponse:

        return UI.buttons(
            text=(
                f"📄 *{case.case_number}*\n\n"
                f"👤 *Parties*\n"
                f"{case.petitioner} vs {case.respondent}\n\n"
                f"🏛️ *Court*\n"
                f"{case.court_name}\n\n"
                f"🔖 *Status*\n"
                f"{case.status}"
            ),
            buttons=Navigation.back_menu(),
        )