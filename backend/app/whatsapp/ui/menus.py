from app.whatsapp.models.response import WhatsAppResponse
from app.whatsapp.ui.builder import UI
from app.whatsapp.ui.ids import (
    MenuId,
    CaseId,
    HearingId,
    NoteId,
    DashboardId,
)


class Menus:

    @staticmethod
    def main() -> WhatsAppResponse:
        """
        Main NyaDesk menu.

        WhatsApp List Messages support a maximum of 10 rows,
        so the current 10-item NyaDesk menu fits in one section.
        """

        return UI.list(
            text=(
                "👋 *NyaDesk*\n\n"
                "Choose an option:"
            ),
            button_text="Open Menu",
            sections=[
                UI.section(
                    "NyaDesk",
                    [
                        UI.row(
                            MenuId.CASES,
                            "📂 Cases",
                            "Case management",
                        ),
                        UI.row(
                            MenuId.HEARINGS,
                            "📅 Today's Hearings",
                            "View today's hearings",
                        ),
                        UI.row(
                            HearingId.MONTH,
                            "📆 This Month's Hearings",
                            "View this month's hearings",
                        ),
                        UI.row(
                            HearingId.UPCOMING,
                            "⏳ Upcoming Hearings",
                            "View upcoming hearings",
                        ),
                        UI.row(
                            CaseId.SEARCH,
                            "🔍 Search Case",
                            "Find a case",
                        ),
                        UI.row(
                            HearingId.ADD,
                            "➕ Add Hearing",
                            "Add a new hearing",
                        ),
                        UI.row(
                            NoteId.ADD,
                            "📝 Add Note",
                            "Add a case note",
                        ),
                        UI.row(
                            CaseId.UPDATE_STATUS,
                            "🔄 Update Case Status",
                            "Update case status",
                        ),
                        UI.row(
                            DashboardId.HOME,
                            "📊 Dashboard",
                            "View dashboard",
                        ),
                        UI.row(
                            CaseId.LIST,
                            "📋 List All Cases",
                            "View all cases",
                        ),
                    ],
                )
            ],
        )

    @staticmethod
    def cases() -> WhatsAppResponse:

        return UI.list(
            text=(
                "📂 *Case Management*\n\n"
                "Choose an option:"
            ),
            button_text="Case Menu",
            sections=[
                UI.section(
                    "Cases",
                    [
                        UI.row(
                            CaseId.ADD,
                            "➕ Add Case",
                            "Create a new case",
                        ),
                        UI.row(
                            CaseId.SEARCH,
                            "🔍 Search Case",
                            "Find a case",
                        ),
                        UI.row(
                            CaseId.LIST,
                            "📋 List All Cases",
                            "View all cases",
                        ),
                        UI.row(
                            CaseId.UPDATE_STATUS,
                            "🔄 Update Status",
                            "Change case status",
                        ),
                    ],
                )
            ],
        )

    @staticmethod
    def hearings() -> WhatsAppResponse:

        return UI.list(
            text=(
                "📅 *Hearings*\n\n"
                "Choose an option:"
            ),
            button_text="Hearing Menu",
            sections=[
                UI.section(
                    "Hearings",
                    [
                        UI.row(
                            HearingId.ADD,
                            "➕ Add Hearing",
                            "Add a hearing",
                        ),
                        UI.row(
                            HearingId.TODAY,
                            "📅 Today's Hearings",
                            "Today's hearings",
                        ),
                        UI.row(
                            HearingId.MONTH,
                            "📆 This Month",
                            "This month's hearings",
                        ),
                        UI.row(
                            HearingId.UPCOMING,
                            "⏳ Upcoming",
                            "Upcoming hearings",
                        ),
                    ],
                )
            ],
        )