# app/whatsapp/flows/add_case.py

from datetime import datetime
from app.database.models.refm_case_status import RefmCaseStatusConstants
from app.dtos.cases_dto import CaseCreate, CourtItem
from app.services.cases_service import CasesService
from app.whatsapp.session_store import set, clear
from app.whatsapp.formatter import format_court_selection, format_case_confirmation, format_case_created
from app.whatsapp.models.response import (
    ResponseType,
    WhatsAppResponse,
)


class AddCaseSteps:
    CASE_NUMBER       = "case_number"
    STATE             = "state"
    COURT             = "court"
    PETITIONER        = "petitioner"
    RESPONDENT        = "respondent"
    NEXT_HEARING_DATE = "next_hearing_date"
    CONFIRM           = "confirm"


def map_input_to_court(message: str, courts: list[CourtItem]) -> CourtItem | None:
    try:
        index = int(message.strip()) - 1
        if index < 0:
            return None
        return courts[index]
    except (ValueError, IndexError):
        return None


def parse_date(text: str):
    return datetime.strptime(text.strip(), "%d-%m-%Y").date()


# ── Start ─────────────────────────────────────────────────────────────────────

async def start_add_case(phone: str, **_) -> WhatsAppResponse:
    set(phone, {
        "flow": "add_case",
        "step": AddCaseSteps.CASE_NUMBER,
        "data": {}
    })
    return WhatsAppResponse(
        response_type=ResponseType.TEXT,
        text="📄 Enter Case Number"
    )


# ── Handle ────────────────────────────────────────────────────────────────────

async def handle_add_case(
    phone: str,
    message: str,
    session: dict,
    cases_service: CasesService,
) -> WhatsAppResponse:
    step = session["step"]
    data = session["data"]

    # 1. Case Number
    if step == AddCaseSteps.CASE_NUMBER:
        if not message.strip():
            return WhatsAppResponse(
                response_type=ResponseType.TEXT,
                text="❌ Case number is required"
            )
        data["case_number"] = message.strip()
        session["step"] = AddCaseSteps.STATE
        
        return WhatsAppResponse(
            response_type=ResponseType.TEXT,
            text="Enter 2-letter state code (e.g. TN, MH, KL, DL)"
        )

    # 2. State → fetch courts
    if step == AddCaseSteps.STATE:
        state = message.strip().upper()
        if len(state) != 2 or not state.isalpha():
            return WhatsAppResponse(
                response_type=ResponseType.TEXT,
                text="❌ Enter exactly 2 letters (e.g. TN for Tamil Nadu, KL for Kerala)"
            )
        courts: list[CourtItem] = await cases_service.get_courts(
            limit=20,
            search=None,
            state_code=state,
            court_type_code=None,
        )
        if not courts:
            return WhatsAppResponse(
                response_type=ResponseType.TEXT,
                text=f"❌ No courts found for state '{state}'. Try another code."
            )
        session["courts"] = courts
        session["step"] = AddCaseSteps.COURT
        return format_court_selection(courts)

    # 3. Court
    elif step == AddCaseSteps.COURT:
        courts = session.get("courts", [])
        court = map_input_to_court(message, courts)
        if not court:
            return WhatsAppResponse(
                response_type=ResponseType.TEXT,
                text=f"❌ Enter a number between 1 and {len(courts)}"
            )
        data["court_code"] = court.court_code
        data["court_name"] = court.court_name   # save name for confirmation display
        session["step"] = AddCaseSteps.PETITIONER
        return WhatsAppResponse(
            response_type=ResponseType.TEXT,
            text="👤 Enter Petitioner Name"
        )

    # 4. Petitioner
    elif step == AddCaseSteps.PETITIONER:
        if not message.strip():
            return WhatsAppResponse(
                response_type=ResponseType.TEXT,
                text="❌ Petitioner name is required"
            )
        data["petitioner"] = message.strip()
        session["step"] = AddCaseSteps.RESPONDENT
        return WhatsAppResponse(
            response_type=ResponseType.TEXT,
            text="👤 Enter Respondent Name"
        )

    # 5. Respondent
    elif step == AddCaseSteps.RESPONDENT:
        if not message.strip():
            return WhatsAppResponse(
                response_type=ResponseType.TEXT,
                text="❌ Respondent name is required"
            )
        data["respondent"] = message.strip()
        session["step"] = AddCaseSteps.NEXT_HEARING_DATE
        return WhatsAppResponse(
            response_type=ResponseType.TEXT,
            text="📅 Enter Next Hearing Date (DD-MM-YYYY) or type SKIP"
        )

    # 6. Hearing date
    elif step == AddCaseSteps.NEXT_HEARING_DATE:
        if message.strip().lower() != "skip":
            try:
                data["next_hearing_date"] = parse_date(message)
            except ValueError:
                return WhatsAppResponse(
                    response_type=ResponseType.TEXT,
                    text="❌ Invalid date format. Use DD-MM-YYYY (e.g. 25-07-2026) or type SKIP"
                )
        session["step"] = AddCaseSteps.CONFIRM
        return format_case_confirmation(data)

    # 7. Confirm
    elif step == AddCaseSteps.CONFIRM:
        if message.strip().lower() not in ["yes", "y"]:
            clear(phone)
            return WhatsAppResponse(
                response_type=ResponseType.TEXT,
                text="❌ Cancelled. Type MENU to go back."
            )

        # Build payload — pass status_code in constructor, never mutate after
        payload = CaseCreate(
            case_number=data["case_number"],
            court_code=data["court_code"],
            petitioner=data["petitioner"],
            respondent=data["respondent"],
            next_hearing_date=data.get("next_hearing_date"),
            status_code=RefmCaseStatusConstants.ACTIVE,
        )

        await cases_service.cases_add(payload=payload)
        clear(phone)
        return format_case_created(data)

    return WhatsAppResponse(
        response_type=ResponseType.TEXT,
        text="❌ Something went wrong. Type MENU to restart."
    )
