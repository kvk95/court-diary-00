# app/whatsapp/flows/list_cases.py

from app.services.cases_service import CasesService
from app.whatsapp.session_store import set, clear
from app.whatsapp.formatter import format_case_detail, format_cases_page

PAGE_SIZE = 5


class ListCasesSteps:
    BROWSE = "browse"   # showing a page of results
    DETAIL = "detail"   # showing a single case detail


# ── Start ─────────────────────────────────────────────────────────────────────

async def start_list_cases(phone: str) -> str:
    # Initialise session; handler will fetch page 1 on the first real message.
    # We return the prompt immediately without a DB call so the start is instant.
    set(phone, {
        "flow":        "list_cases",
        "step":        ListCasesSteps.BROWSE,
        "page":        0,          # 0 = "not fetched yet"
        "total_pages": 1,
        "records":     [],
    })
    return (
        "📁 *All Cases*\n\n"
        "Type *N* for next page, *P* for previous, or a number to view details.\n\n"
        "_Loading page 1..._\n\n"
        "Reply *GO* to load the first page."
    )


# ── Handle ────────────────────────────────────────────────────────────────────

async def handle_list_cases(
    phone: str,
    message: str,
    session: dict,
    cases_service: CasesService,
) -> str:
    step = session["step"]
    msg  = message.strip().lower()

    # ── Browsing ──────────────────────────────────────────────────────────────
    if step == ListCasesSteps.BROWSE:
        current_page = session.get("page", 0)
        total_pages  = session.get("total_pages", 1)

        # First load or explicit "go"
        if current_page == 0 or msg in ("go", "start", "load"):
            return await _fetch_and_show(phone, session, 1, cases_service)

        if msg in ("n", "next"):
            if current_page >= total_pages:
                return f"📄 Already on the last page ({current_page}/{total_pages})."
            return await _fetch_and_show(phone, session, current_page + 1, cases_service)

        if msg in ("p", "prev", "previous", "b", "back"):
            if current_page <= 1:
                return "📄 Already on the first page."
            return await _fetch_and_show(phone, session, current_page - 1, cases_service)

        # Number → open case detail
        records = session.get("records", [])
        try:
            idx = int(msg) - 1
            if idx < 0 or idx >= len(records):
                raise ValueError
        except (ValueError, TypeError):
            nav = "N/P" if total_pages > 1 else ""
            hint = f", *{nav}* to change page" if nav else ""
            return f"❌ Enter a number (1–{len(records)}){hint}."

        picked = records[idx]
        case   = await cases_service.cases_get_by_id(case_id=picked["case_id"])
        session["step"] = ListCasesSteps.DETAIL
        return format_case_detail(case) + "\n\n_Reply *B* to return to the list_"

    # ── Detail — back to list ─────────────────────────────────────────────────
    if step == ListCasesSteps.DETAIL:
        if msg in ("b", "back", "list"):
            session["step"] = ListCasesSteps.BROWSE
            # Re-show the current page (no extra DB call — records still in session)
            return _render_current_page(session)
        return "_Reply *B* to return to the list, or type *MENU* to start over._"

    clear(phone)
    return "❌ Something went wrong. Type MENU to restart."


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _fetch_and_show(
    phone: str,
    session: dict,
    page: int,
    cases_service: CasesService,
) -> str:
    result  = await cases_service.cases_get_paged(
        page=page,
        limit=PAGE_SIZE,
        sort_by="updated_date",
    )
    paging  = result.paging
    records = result.records

    if not records:
        if page == 1:
            clear(phone)
            return "📁 No cases found.\n\nType *MENU* to go back."
        # Edge case: jumped past last page
        return f"📄 No records on page {page}. Type *P* to go back."

    # Update session in-place (keeps the same dict object handler.py holds)
    session.update({
        "step":        ListCasesSteps.BROWSE,
        "page":        paging.number,
        "total_pages": paging.total_pages,
        "records":     [
            {"case_id": c.case_id, "case_number": c.case_number}
            for c in records
        ],
    })

    from app.whatsapp.formatter import format_cases_page
    return format_cases_page(records, paging)


def _render_current_page(session: dict) -> str:
    """Re-render the current page from session data without a DB call."""
    records     = session.get("records", [])
    page        = session.get("page", 1)
    total_pages = session.get("total_pages", 1)

    if not records:
        return "📁 No cases.\n\nType *MENU* to go back."

    lines = [f"📁 *Cases* — Page {page}/{total_pages}\n"]
    for i, r in enumerate(records, 1):
        lines.append(f"{i}. {r['case_number']}")
    lines.append("\n_Type a number to view details_")
    if page < total_pages:
        lines.append("_N — next page_")
    if page > 1:
        lines.append("_P — previous page_")
    return "\n".join(lines)
