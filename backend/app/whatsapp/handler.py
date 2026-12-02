import httpx
import logging
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.database.models.refm_modules import RefmModulesEnum
from app.services.base.secured_base_service import BaseSecuredService
from app.services.calendar_service import CalendarService
from app.services.cases_service import CasesService
from app.services.dashboard_service import DashboardService
from app.whatsapp.flow_registry import FLOW_REGISTRY, START_REGISTRY
from app.whatsapp.menu_map import MENU_MAP
from app.whatsapp.session_store import get, clear
from app.whatsapp.router import Router
from app.whatsapp.models.response import (
    ResponseType,
    WhatsAppResponse,
)
from app.whatsapp.ui.ids import (
    NavigationId, CaseId, HearingId, DashboardId, NoteId,
)
from app.whatsapp.ui.menus import Menus

__import__("app.whatsapp.flows") # — executes flows/__init__.py → registers all flows

# Non-flow quick actions
from app.whatsapp.flows.today_hearings import handle_today_hearings
from app.whatsapp.flows.month_hearings import handle_month_hearings
from app.whatsapp.flows.upcoming_hearings import handle_upcoming_hearings
from app.whatsapp.flows.dashboard import handle_dashboard

logger = logging.getLogger(__name__)
logger.info(f"FLOW_REGISTRY: {list(FLOW_REGISTRY.keys())}")

_GLOBAL_COMMANDS = {
    "menu", 
    "0", 
    "cancel", 
    "quit", 
    "exit",
    
    # WhatsApp navigation IDs
    NavigationId.MENU,
    NavigationId.CANCEL,}

# Explicit menu selections must interrupt an in-progress workflow. The values
# are legacy flow registry names or quick-action identifiers.
MENU_FLOW_ACTIONS = {
    CaseId.ADD: "add_case",
    CaseId.LIST: "list_cases",
    CaseId.UPDATE_STATUS: "update_case_status",
    HearingId.ADD: "add_hearing",
}

MENU_QUICK_ACTIONS = {
    HearingId.TODAY: "today",
    HearingId.MONTH: "month",
    HearingId.UPCOMING: "upcoming",
    DashboardId.HOME: "dashboard",
    # IDs emitted by the older formatter are retained during migration.
    "menu_today": "today",
    "menu_month": "month",
    "menu_upcoming": "upcoming",
    "menu_dashboard": "dashboard",
}

LEGACY_ROUTE_ALIASES = {
    "menu_add_case": CaseId.ADD,
    "menu_search_case": CaseId.SEARCH,
    "menu_list_cases": CaseId.LIST,
    "menu_update_status": CaseId.UPDATE_STATUS,
    "menu_add_hearing": HearingId.ADD,
    "menu_add_note": NoteId.ADD,
}


class WhatsAppService(BaseSecuredService):
    def __init__(
        self,
        session: AsyncSession,
        module_code: Optional[RefmModulesEnum],
        cases_service: Optional[CasesService] = None,
        calendar_service: Optional[CalendarService] = None,
        dashboard_service: Optional[DashboardService] = None,
    ):
        super().__init__(session=session, module_code=module_code)
        self.cases_service = cases_service or CasesService(session=session, module_code=module_code)
        self.calendar_service = calendar_service or CalendarService(session=session, module_code=module_code)
        self.dashboard_service = dashboard_service or DashboardService(session=session, module_code=module_code)

        # ✅ Ensure your .env has: META_BASE_URL=https://graph.facebook.com/v25.0/{PHONE_NUMBER_ID}/messages
        self.api_url = settings.META_BASE_URL

    async def _execute_route(
        self,
        handler,
        phone: str,
        message: str,
    ):
        """
        Execute a new-style WhatsApp handler.

        If there is no active session, start the handler.
        If the handler is already active, continue it.
        """

        session = get(phone)

        # New handler is being started
        if session is None:
            logger.info(
                "ROUTER START phone=%s handler=%s",
                phone,
                handler.__class__.__name__,
            )

            return await handler.start(
                phone=phone,
                cases_service=self.cases_service,
            )

        # New handler is already active
        logger.info(
            "ROUTER HANDLE phone=%s handler=%s step=%s",
            phone,
            session.handler,
            session.step,
        )

        return await handler.handle(
            phone=phone,
            message=message,
            session=session,
            cases_service=self.cases_service,
        )

    async def handle_message(
        self,
        phone: str,
        message: str,
    ):
        msg = message.strip()
        msg_lower = msg.lower()

        logger.info("PHONE=%s", phone)
        logger.info("MESSAGE=%s", msg)

        # ─────────────────────────────────────────────
        # 1. Global commands
        # ─────────────────────────────────────────────

        if msg_lower in _GLOBAL_COMMANDS:
            logger.info(
                "GLOBAL COMMAND phone=%s command=%s",
                phone,
                msg_lower,
            )

            clear(phone)

            return Menus.main()

        if msg_lower in ("help", NavigationId.HELP):
            return WhatsAppResponse(
                response_type=ResponseType.TEXT,
                text=(
                    "ℹ️ You can type MENU to return to the main menu, "
                    "CANCEL to stop the current task, or BACK where the "
                    "current workflow supports it. Follow the prompt for "
                    "the information requested at each step."
                ),
            )

        # ─────────────────────────────────────────────
        # 2. Explicit menu selections interrupt active workflows.
        # Interactive response IDs contain a colon, while ordinary workflow
        # answers (including numeric case selections) do not match these IDs.
        # ─────────────────────────────────────────────

        action_id = LEGACY_ROUTE_ALIASES.get(msg_lower, msg)

        if action_id in MENU_FLOW_ACTIONS:
            clear(phone)
            flow_name = MENU_FLOW_ACTIONS[action_id]
            starter = START_REGISTRY.get(flow_name)
            if starter:
                return await starter(phone, cases_service=self.cases_service)
            logger.error("No start handler registered for menu action %s", msg)
            return Menus.main()

        if action_id in MENU_QUICK_ACTIONS:
            clear(phone)
            action = MENU_QUICK_ACTIONS[action_id]
            if action == "today":
                return await handle_today_hearings(self.calendar_service)
            if action == "month":
                return await handle_month_hearings(self.calendar_service)
            if action == "upcoming":
                return await handle_upcoming_hearings(self.calendar_service)
            if action == "dashboard":
                return await handle_dashboard(self.dashboard_service, self.current_user)

        # Explicitly registered new-style routes also take precedence over
        # the currently active workflow (e.g. Cases menu, Hearings menu).
        explicit_route = Router.resolve(action_id)
        if explicit_route:
            clear(phone)
            return await explicit_route.start(
                phone=phone,
                cases_service=self.cases_service,
            )

        # ─────────────────────────────────────────────
        # 3. Check active session
        # ─────────────────────────────────────────────

        session = get(phone)

        logger.info(
            "SESSION=%s",
            session,
        )

        if session:

            logger.info(
                "ACTIVE HANDLER=%s STEP=%s",
                session.handler,
                session.step,
            )

            # New architecture
            if session.handler and Router.has(session.handler):

                handler = Router.resolve(
                    session.handler,
                )

                if handler:

                    logger.info(
                        "ROUTER ACTIVE HANDLER=%s",
                        handler.__class__.__name__,
                    )

                    return await handler.handle(
                        phone=phone,
                        message=msg,
                        session=session,
                        cases_service=self.cases_service,
                    )

            # ─────────────────────────────────────────
            # Temporary legacy architecture
            # ─────────────────────────────────────────

            flow = session.handler or ""

            if flow:
                handler = FLOW_REGISTRY.get(flow)

                if handler:

                    logger.info(
                        "LEGACY FLOW=%s HANDLER=%s",
                        flow,
                        getattr(
                            handler,
                            "__name__",
                            str(handler),
                        ),
                    )

                    try:
                        return await handler(
                            phone,
                            msg,
                            session,
                            self.cases_service,
                        )

                    except Exception:
                        logger.exception(
                            "Legacy flow crashed: %s",
                            flow,
                        )
                        raise

            logger.warning(
                "Unknown session handler=%s phone=%s",
                session.handler,
                phone,
            )

            clear(phone)

            return Menus.main()

        # ─────────────────────────────────────────────
        # 3. NEW ROUTER
        # ─────────────────────────────────────────────

        route = Router.resolve(msg)

        if route:

            logger.info(
                "NEW ROUTE=%s HANDLER=%s",
                msg,
                route.__class__.__name__,
            )

            try:
                return await route.start(
                    phone=phone,
                    cases_service=self.cases_service,
                )

            except Exception:
                logger.exception(
                    "New route crashed: %s",
                    msg,
                )
                raise

        # ─────────────────────────────────────────────
        # 4. Legacy menu handling
        # ─────────────────────────────────────────────

        flow_name = MENU_MAP.get(msg_lower)

        if flow_name:

            starter = START_REGISTRY.get(flow_name)

            if starter:

                return await starter(
                    phone,
                    cases_service=self.cases_service,
                )

        # ─────────────────────────────────────────────
        # 5. Non-flow actions
        # ─────────────────────────────────────────────

        if msg_lower in ("2", "today hearings"):
            return await handle_today_hearings(
                self.calendar_service,
            )

        if msg_lower in ("3", "month hearings"):
            return await handle_month_hearings(
                self.calendar_service,
            )

        if msg_lower in ("4", "upcoming"):
            return await handle_upcoming_hearings(
                self.calendar_service,
            )

        if msg_lower in ("9", "dashboard"):
            return await handle_dashboard(
                self.dashboard_service,
                self.current_user,
            )

        return Menus.main()

    async def send_text(self, to_phone: str, message: str) -> bool:
        """Outbound message via Meta Graph API"""
        headers = {
            "Authorization": f"Bearer {settings.META_ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }
        payload = {
            "messaging_product": "whatsapp",
            "to": to_phone,
            "type": "text",
            "text": {"body": message}
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(self.api_url, headers=headers, json=payload)
                response.raise_for_status()
                logger.info(f"✅ Sent WhatsApp reply to {to_phone}")
                return True
        except httpx.HTTPStatusError as e:
            logger.error(f"❌ Meta API Error: {e.response.status_code} | {e.response.text}")
            return False
        except Exception as e:
            logger.error(f"❌ Failed to send WhatsApp message: {e}")
            return False

    async def send_response(
        self,
        to_phone: str,
        response: WhatsAppResponse,
    ) -> bool:

        match response.response_type:

            case ResponseType.TEXT:
                return await self.send_text(
                    to_phone,
                    response.text,
                )

            case ResponseType.BUTTONS:
                return await self.send_buttons(
                    to_phone,
                    response,
                )

            case ResponseType.LIST:
                return await self.send_list(
                    to_phone,
                    response,
                )

        return False

    async def send_buttons(
        self,
        to_phone: str,
        response: WhatsAppResponse,
    ) -> bool:

        headers = {
            "Authorization": f"Bearer {settings.META_ACCESS_TOKEN}",
            "Content-Type": "application/json",
        }

        payload = {
            "messaging_product": "whatsapp",
            "to": to_phone,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {
                    "text": response.text
                },
                "action": {
                    "buttons": [
                        {
                            "type": "reply",
                            "reply": {
                                "id": b.id,
                                "title": b.title
                            }
                        }
                        for b in response.buttons[:3]
                    ]
                }
            }
        }

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.post(
                    self.api_url,
                    headers=headers,
                    json=payload
                )
                r.raise_for_status()
                return True

        except Exception:
            logger.exception("Failed sending buttons")
            return False

    async def send_list(
        self,
        to_phone: str,
        response: WhatsAppResponse,
    ) -> bool:

        headers = {
            "Authorization": f"Bearer {settings.META_ACCESS_TOKEN}",
            "Content-Type": "application/json",
        }

        payload = {
            "messaging_product": "whatsapp",
            "to": to_phone,
            "type": "interactive",
            "interactive": {
                "type": "list",
                "body": {
                    "text": response.text
                },
                "action": {
                    "button": response.button_text,
                    "sections": [
                        {
                            "title": section.title,
                            "rows": [
                                {
                                    "id": row.id,
                                    "title": row.title,
                                    "description": row.description
                                }
                                for row in section.rows
                            ]
                        }
                        for section in response.sections
                    ]
                }
            }
        }

        try:
            logger.info(
                "📤 WhatsApp LIST payload: %s",
                payload,
            )
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.post(
                    self.api_url,
                    headers=headers,
                    json=payload
                )

                logger.info(
                    "📤 WhatsApp LIST response: %s %s",
                    r.status_code,
                    r.text,
                )

                r.raise_for_status()

                logger.info(
                    "✅ Sent WhatsApp LIST to %s",
                    to_phone,
                )
                
                return True

        except Exception:
            logger.exception("Failed sending list")
            return False