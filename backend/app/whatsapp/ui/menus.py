from app.whatsapp.models.response import WhatsAppResponse
from app.whatsapp.ui.builder import UI
from app.whatsapp.ui.ids import (
    MenuId,
    CaseId,
    HearingId,
    NoteId,
    DashboardId,
    NavigationId,
)


class Menus:
    """WhatsApp menu definitions for NyaDesk."""

    @staticmethod
    def main() -> WhatsAppResponse:
        """Main menu: five user-intent categories/actions."""
        return UI.list(
            text=(
                "👋 *NyaDesk*\n\n"
                "Welcome! What would you like to do?"
            ),
            button_text="Open Menu",
            sections=[
                UI.section(
                    "NyaDesk",
                    [
                        UI.row(
                            MenuId.CASES,
                            "📂 Case Management",
                            "Search, add, browse and update cases",
                        ),
                        UI.row(
                            MenuId.HEARINGS,
                            "📅 Hearings",
                            "Today, upcoming, monthly and add hearing",
                        ),
                        UI.row(
                            MenuId.NOTES,
                            "📝 Case Notes",
                            "Add a note to a case",
                        ),
                        UI.row(
                            DashboardId.HOME,
                            "📊 Dashboard",
                            "View case and hearing summary",
                        ),
                        UI.row(
                            CaseId.SEARCH,
                            "🔎 Quick Search",
                            "Find a case quickly",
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
                "Select an action:"
            ),
            button_text="Case Menu",
            sections=[
                UI.section(
                    "Cases",
                    [
                        UI.row(
                            CaseId.ADD,
                            "➕ Add New Case",
                            "Create a new case",
                        ),
                        UI.row(
                            CaseId.SEARCH,
                            "🔍 Search Case",
                            "Find by case number or party name",
                        ),
                        UI.row(
                            CaseId.LIST,
                            "📋 Browse All Cases",
                            "Browse cases with pagination",
                        ),
                        UI.row(
                            CaseId.UPDATE_STATUS,
                            "🔄 Update Case Status",
                            "Change a case status",
                        ),
                        UI.row(
                            NavigationId.MENU,
                            "🏠 Main Menu",
                            "Return to the main menu",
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
                "Manage your hearing schedule:"
            ),
            button_text="Hearing Menu",
            sections=[
                UI.section(
                    "Hearings",
                    [
                        UI.row(
                            HearingId.TODAY,
                            "📅 Today's Hearings",
                            "View today's schedule",
                        ),
                        UI.row(
                            HearingId.UPCOMING,
                            "⏳ Upcoming Hearings",
                            "View future hearings",
                        ),
                        UI.row(
                            HearingId.MONTH,
                            "📆 This Month's Hearings",
                            "View monthly schedule",
                        ),
                        UI.row(
                            HearingId.ADD,
                            "➕ Add Hearing",
                            "Schedule a hearing for a case",
                        ),
                        UI.row(
                            NavigationId.MENU,
                            "🏠 Main Menu",
                            "Return to the main menu",
                        ),
                    ],
                )
            ],
        )

    @staticmethod
    def notes() -> WhatsAppResponse:
        return UI.list(
            text=(
                "📝 *Case Notes*\n\n"
                "Manage notes for your cases:"
            ),
            button_text="Notes Menu",
            sections=[
                UI.section(
                    "Case Notes",
                    [
                        UI.row(
                            NoteId.ADD,
                            "➕ Add Note",
                            "Add a note to a case",
                        ),
                        UI.row(
                            NavigationId.MENU,
                            "🏠 Main Menu",
                            "Return to the main menu",
                        ),
                    ],
                )
            ],
        )
