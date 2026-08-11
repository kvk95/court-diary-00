# app/whatsapp/formatter.py

from app.dtos.cases_dto import CourtItem
from app.whatsapp.models.response import (
    ListRow,
    ListSection,
    ResponseType,
    WhatsAppResponse,
)
from app.whatsapp.ui.navigation import Navigation


# ── Main Menu ─────────────────────────────────────────────────────────────────

def main_menu() -> WhatsAppResponse:

    return WhatsAppResponse(
        response_type=ResponseType.LIST,
        text="👋 Welcome to NyaDesk\n\nChoose an option",
        button_text="Open Menu",
        sections=[
            ListSection(
                title="📂 Cases",
                rows=[
                    ListRow("menu_add_case", "➕ Add Case"),
                    ListRow("menu_search_case", "🔍 Search Case"),
                    ListRow("menu_list_cases", "📋 List All Cases"),
                    ListRow("menu_update_status", "✏️ Update Status"),
                ],
            ),
            ListSection(
                title="📅 Hearings",
                rows=[
                    ListRow("menu_today", "📅 Today's Hearings"),
                    ListRow("menu_month", "📆 This Month"),
                    ListRow("menu_upcoming", "⏳ Upcoming"),
                    ListRow("menu_add_hearing", "➕ Add Hearing"),
                ],
            ),
            ListSection(
                title="📝 Notes & Reports",
                rows=[
                    ListRow("menu_add_note", "📝 Add Note"),
                    ListRow("menu_dashboard", "📊 Dashboard"),
                ],
            ),
        ],
    )


# ── Add Case ──────────────────────────────────────────────────────────────────

def format_court_selection(courts: list[CourtItem]) -> WhatsAppResponse:
    msg = "🏛 Select Court:\n\n"
    for i, c in enumerate(courts, 1):
        msg += f"{i}. {c.court_name}\n"
    msg += "\nReply with number"
    return WhatsAppResponse(response_type=ResponseType.TEXT, text=msg)


def format_case_confirmation(data: dict) -> WhatsAppResponse:
    court = data.get("court_name") or data.get("court_code", "N/A")
    hearing = data.get("next_hearing_date", "Not set")
    msg = (
        "📄 *Confirm Case*\n\n"
        f"📁 {data['case_number']}\n"
        f"🏛 {court}\n"
        f"👤 {data['petitioner']} vs {data['respondent']}\n"
        f"📅 Next hearing: {hearing}\n\n"
        "Reply *YES* to confirm or *NO* to cancel"
    )
    return WhatsAppResponse(response_type=ResponseType.TEXT, text=msg)


def format_case_created(data: dict) -> WhatsAppResponse:
    msg = (
        "✅ *Case Added*\n\n"
        f"📁 {data['case_number']}\n"
        f"👤 {data['petitioner']} vs {data['respondent']}\n"
        f"🏛 {data.get('court_code', '')}\n"
        f"📅 Next hearing: {data.get('next_hearing_date', 'Not set')}"
    )
    return WhatsAppResponse(response_type=ResponseType.TEXT, text=msg)


# ── Calendar / Hearings ───────────────────────────────────────────────────────

def format_today_hearings(events) -> WhatsAppResponse:
    if not events:
        return WhatsAppResponse(response_type=ResponseType.TEXT, text="📅 No hearings today")

    msg = "📅 *Today's Hearings*\n\n"
    for i, e in enumerate(events, 1):
        msg += (
            f"{i}. {e.case_number}\n"
            f"   {e.petitioner} vs {e.respondent}\n"
            f"   🏛 {e.court_name or ''}\n"
        )
        if e.purpose_description:
            msg += f"   📌 {e.purpose_description}\n"
        if e.status_description:
            msg += f"   🔖 {e.status_description}\n"
        msg += "\n"
    return WhatsAppResponse(response_type=ResponseType.TEXT, text=msg)


def format_month_hearings(result) -> WhatsAppResponse:
    events = result.events
    if not events:
        return WhatsAppResponse(response_type=ResponseType.TEXT, text="📅 No hearings this month")

    msg = "📅 *This Month's Hearings*\n\n"
    msg += f"Total: {result.total_hearings}\n"
    msg += f"Upcoming: {result.upcoming_count}\n"
    msg += f"Completed: {result.completed_count}\n\n"

    for i, e in enumerate(events[:10], 1):
        msg += (
            f"{i}. {e.event_date.strftime('%d-%b')}\n"
            f"   {e.case_number}\n"
            f"   🏛 {e.court_name or ''}\n\n"
        )
    if len(events) > 10:
        msg += f"...and {len(events) - 10} more\n"
    return WhatsAppResponse(response_type=ResponseType.TEXT, text=msg)


def format_upcoming_hearings(events) -> WhatsAppResponse:
    if not events:
        return WhatsAppResponse(response_type=ResponseType.TEXT, text="📅 No upcoming hearings")

    msg = "📅 *Upcoming Hearings*\n\n"
    for i, e in enumerate(events[:10], 1):
        msg += (
            f"{i}. {e.event_date.strftime('%d-%b')}\n"
            f"   {e.case_number}\n"
            f"   {e.petitioner} vs {e.respondent}\n"
            f"   🏛 {e.court_name or ''}\n"
        )
        if e.purpose_description:
            msg += f"   📌 {e.purpose_description}\n"
        msg += "\n"
    if len(events) > 10:
        msg += f"...and {len(events) - 10} more\n"
    return WhatsAppResponse(response_type=ResponseType.TEXT, text=msg)


def format_range_hearings(events, title: str = "📅 Hearings") -> WhatsAppResponse:
    if not events:
        return WhatsAppResponse(response_type=ResponseType.TEXT, text=f"{title}\n\nNo hearings found")

    msg = f"{title}\n\n"
    for i, e in enumerate(events[:10], 1):
        msg += (
            f"{i}. {e.event_date.strftime('%d-%b')}\n"
            f"   {e.case_number}\n"
            f"   {e.petitioner} vs {e.respondent}\n"
            f"   🏛 {e.court_name or ''}\n"
        )
        if e.purpose_description:
            msg += f"   📌 {e.purpose_description}\n"
        msg += "\n"
    if len(events) > 10:
        msg += f"...and {len(events) - 10} more\n"
    return WhatsAppResponse(response_type=ResponseType.TEXT, text=msg)


# ── Case Search ───────────────────────────────────────────────────────────────

def format_case_search_results(cases: list) -> WhatsAppResponse:
    """cases is a list of CaseListOut / CaseQuickHearingOut objects."""
    if not cases:        
        return WhatsAppResponse(
                    response_type=ResponseType.TEXT,
                    text="🔍 No cases found. Try a different search term."
                )

    msg = "🔍 *Search Results*\n\n"
    for i, c in enumerate(cases, 1):
        msg += f"{i}. {c.case_number}\n"
        msg += f"   {c.petitioner} vs {c.respondent}\n"
        if hasattr(c, "court_name") and c.court_name:
            msg += f"   🏛 {c.court_name}\n"
        if hasattr(c, "status_description") and c.status_description:
            msg += f"   🔖 {c.status_description}\n"
        msg += "\n"
    msg += "Reply with number to view details"
    return WhatsAppResponse(
                    response_type=ResponseType.TEXT,
                    text=msg
                )


def format_case_detail(c) -> WhatsAppResponse:
    """c is a CaseDetailOut object."""
    msg = (
        f"📁 *{c.case_number}*\n\n"
        f"👤 {c.petitioner}\n"
        f"   vs {c.respondent}\n\n"
        f"🏛 {c.court_name or c.court_code}\n"
        f"🔖 {c.status_description or c.status_code or 'N/A'}\n"
    )
    if c.next_hearing_date:
        msg += f"📅 Next: {c.next_hearing_date}\n"
    if c.last_hearing_date:
        msg += f"📅 Last: {c.last_hearing_date}\n"
    msg += (
        f"\n📊 Hearings: {c.total_hearings}  "
        f"Notes: {c.total_notes}  "
        f"Clients: {c.linked_clients}\n"
    )
    return WhatsAppResponse(response_type=ResponseType.TEXT, text=msg)


# ── List Cases (paginated) ────────────────────────────────────────────────────

def format_cases_page(records: list, paging) -> WhatsAppResponse:
    page        = paging.number
    total_pages = paging.total_pages
    total       = paging.total_records

    lines = [f"📁 *Cases* — Page {page}/{total_pages}  ({total} total)\n"]

    for i, c in enumerate(records, 1):
        line = f"{i}. {c.case_number}\n   {c.petitioner} vs {c.respondent}"
        if getattr(c, "status_description", None):
            line += f"\n   🔖 {c.status_description}"
        if getattr(c, "next_hearing_date", None):
            line += f"\n   📅 {c.next_hearing_date}"
        lines.append(line)

    lines.append("\n_Type a number to view full details_")
    nav = []
    if not paging.last:
        nav.append("*N* — next")
    if not paging.first:
        nav.append("*P* — previous")
    if nav:
        lines.append("_" + "  |  ".join(nav) + "_")

    return WhatsAppResponse(response_type=ResponseType.TEXT, text="\n".join(lines))


# ── Add Hearing ───────────────────────────────────────────────────────────────

def format_hearing_confirmation(data: dict, case_number: str) -> WhatsAppResponse:
    msg = (
        "📅 *Confirm Hearing*\n\n"
        f"Case: {case_number}\n"
        f"Date: {data['hearing_date']}\n"
        f"Purpose: {data.get('purpose_description', 'Not set')}\n\n"
        "Reply *YES* to confirm or *NO* to cancel"
    )
    return WhatsAppResponse(response_type=ResponseType.TEXT, text=msg)


def format_hearing_created(case_number: str, hearing_date) -> WhatsAppResponse:
    msg = (
        "✅ *Hearing Added*\n\n"
        f"📁 {case_number}\n"
        f"📅 {hearing_date}"
    )
    return WhatsAppResponse(response_type=ResponseType.TEXT, text=msg)


# ── Add Note ──────────────────────────────────────────────────────────────────

def format_note_confirmation(
    case_number: str,
    note_text: str,
) -> WhatsAppResponse:

    return WhatsAppResponse(
        response_type=ResponseType.BUTTONS,
        text=(
            f"📝 Confirm Note\n\n"
            f"Case: {case_number}\n"
            f"Note: {note_text}\n\n"
            f"Save this note?"
        ),
        buttons=Navigation.confirm(),
    )


def format_note_created(case_number: str) -> WhatsAppResponse:
    return WhatsAppResponse(
        response_type=ResponseType.BUTTONS,
        text=f"✅ Note saved for *{case_number}*",
        buttons=[
            Navigation.menu(),
        ],
    )


# ── Update Case Status ────────────────────────────────────────────────────────

def format_status_confirmation(case_number: str, new_status: str) -> WhatsAppResponse:
    msg = (
        f"Update *{case_number}* status to *{new_status}*?\n\n"
        "Reply *YES* to confirm or *NO* to cancel"
    )
    return WhatsAppResponse(response_type=ResponseType.TEXT, text=msg)


def format_status_updated(case_number: str, new_status: str) -> WhatsAppResponse:
    return WhatsAppResponse(
        response_type=ResponseType.TEXT,
        text=f"✅ *{case_number}* status updated to *{new_status}*"
    )


# ── Dashboard ─────────────────────────────────────────────────────────────────

def format_dashboard(d) -> WhatsAppResponse:
    msg = (
        f"👋 *{d.greeting}, {d.user_first_name}*\n\n"
        f"📁 Active cases: {d.active_cases_count}\n"
        f"📅 Today's hearings: {d.today_hearings_count}\n"
    )

    if d.overdue_cases:
        msg += f"\n⚠️ *Overdue ({len(d.overdue_cases)})*\n"
        for c in d.overdue_cases[:3]:
            msg += f"  • {c.case_number} — {c.petitioner}\n"
        if len(d.overdue_cases) > 3:
            msg += f"  ...and {len(d.overdue_cases) - 3} more\n"

    if d.todays_hearings:
        msg += f"\n📅 *Today*\n"
        for h in d.todays_hearings[:5]:
            msg += f"  • {h.case_number} — {h.petitioner} vs {h.respondent}\n"
            if h.purpose_description:
                msg += f"    📌 {h.purpose_description}\n"

    if d.tomorrows_hearings:
        msg += f"\n📅 *Tomorrow*\n"
        for h in d.tomorrows_hearings[:5]:
            msg += f"  • {h.case_number} — {h.petitioner} vs {h.respondent}\n"

    return WhatsAppResponse(response_type=ResponseType.TEXT, text=msg)
