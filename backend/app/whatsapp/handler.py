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
from app.whatsapp.formatter import main_menu

# Flows
import app.whatsapp.flows as _ # noqa: F401 — triggers register_flow() in flows/__init__.py
from app.whatsapp.flows.today_hearings import handle_today_hearings
from app.whatsapp.flows.month_hearings import handle_month_hearings
from app.whatsapp.flows.upcoming_hearings import handle_upcoming_hearings
from app.whatsapp.flows.dashboard import handle_dashboard

logger = logging.getLogger(__name__)

_GLOBAL_COMMANDS = {"menu", "0", "cancel", "quit", "exit"}

_GENERIC_ERROR_REPLY = (
    "Something went wrong on our end. Your in-progress entry was cleared "
    "so you can start fresh.\n\nType *MENU* to begin."
)


class WhatsAppService(BaseSecuredService):
    def __init__(
        self,
        session: AsyncSession,
        module_code: Optional[RefmModulesEnum] = None,
        cases_service: Optional[CasesService] = None,
        calendar_service: Optional[CalendarService] = None,
        dashboard_service: Optional[DashboardService] = None,
    ):
        # NOTE: WhatsApp users reach this code via Meta's webhook, not via an
        # OAuth bearer token, so BaseSecuredService.current_user can't be
        # populated the normal (JWT) way. Whoever wires up the webhook needs
        # to resolve `current_user` from the inbound phone number (e.g. a
        # `users.whatsapp_phone` lookup) and set it on this service *before*
        # any flow that touches `self.current_user` runs (currently only the
        # dashboard flow does). Leaving this unresolved will raise an
        # AttributeError/None access the first time someone opens option 9.
        super().__init__(session=session, module_code=module_code)
        self.cases_service = cases_service or CasesService(session=session, module_code=module_code)
        self.calendar_service = calendar_service or CalendarService(session=session, module_code=module_code)
        self.dashboard_service = dashboard_service or DashboardService(session=session, module_code=module_code)

        # Ensure your .env has: META_BASE_URL=https://graph.facebook.com/v25.0/{PHONE_NUMBER_ID}/messages
        self.api_url = settings.META_BASE_URL

    async def handle_message(self, phone: str, message: str) -> str:
        msg = message.strip()
        msg_lower = msg.lower()

        # -- Global reset --------------------------------------------------
        if msg_lower in _GLOBAL_COMMANDS:
            clear(phone)
            return main_menu()

        session = get(phone)

        # -- Active flow ------------------------------------------------------
        if session:
            flow = session.get("flow", "")
            handler = FLOW_REGISTRY.get(flow)
            if handler:
                try:
                    return await handler(
                        phone,
                        msg,
                        session,
                        self.cases_service,
                    )
                except Exception:
                    # A downstream call (DB/API) blew up mid-flow. Without this,
                    # the exception bubbles to the webhook, Meta gets no 200,
                    # AND the user's session is left dangling on a step they
                    # can never get past (since nothing cleared it).
                    logger.exception(
                        "WhatsApp flow '%s' crashed for %s on message %r",
                        flow, phone, msg,
                    )
                    clear(phone)
                    return _GENERIC_ERROR_REPLY

            clear(phone)
            return main_menu()

        # -- Start new flow -----------------------------------------------
        flow_name = MENU_MAP.get(msg_lower)
        if flow_name:
            starter = START_REGISTRY.get(flow_name)
            if starter:
                return await starter(phone)

        # -- Non-flow actions -----------------------------------------------
        try:
            if msg_lower in ("2", "today hearings"):
                return await handle_today_hearings(self.calendar_service)
            if msg_lower in ("3", "month hearings"):
                return await handle_month_hearings(self.calendar_service)
            if msg_lower in ("4", "upcoming"):
                return await handle_upcoming_hearings(self.calendar_service)
            if msg_lower in ("9", "dashboard"):
                return await handle_dashboard(self.dashboard_service, self.current_user)
        except Exception:
            logger.exception("WhatsApp quick-action '%s' crashed for %s", msg_lower, phone)
            return _GENERIC_ERROR_REPLY

        return main_menu()

    async def send_message_to_user(self, to_phone: str, message: str) -> bool:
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
                logger.info(f"Sent WhatsApp reply to {to_phone}")
                return True
        except httpx.HTTPStatusError as e:
            logger.error(f"Meta API Error: {e.response.status_code} | {e.response.text}")
            return False
        except Exception as e:
            logger.error(f"Failed to send WhatsApp message: {e}")
            return False
