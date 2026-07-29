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
from app.whatsapp.ui.response import ResponseType, WhatsAppResponse

__import__("app.whatsapp.flows") # — executes flows/__init__.py → registers all flows

# Non-flow quick actions
from app.whatsapp.flows.today_hearings import handle_today_hearings
from app.whatsapp.flows.month_hearings import handle_month_hearings
from app.whatsapp.flows.upcoming_hearings import handle_upcoming_hearings
from app.whatsapp.flows.dashboard import handle_dashboard

logger = logging.getLogger(__name__)
logger.info(f"FLOW_REGISTRY: {list(FLOW_REGISTRY.keys())}")

_GLOBAL_COMMANDS = {"menu", "0", "cancel", "quit", "exit"}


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

    async def handle_message(self, phone: str, message: str) -> WhatsAppResponse:
        msg = message.strip()
        msg_lower = msg.lower()

        # ── Global reset ─────────────────────────────────────
        if msg_lower in _GLOBAL_COMMANDS:
            clear(phone)
            return main_menu()

        session = get(phone)

        logger.info("PHONE=%s", phone)
        logger.info("SESSION=%s", session)
        logger.info("MESSAGE=%s", msg)

        # ── Active flow ─────────────────────────────────────
        if session:
            flow = session.get("flow", "")
            logger.info("FLOW    : %s", flow)
            handler = FLOW_REGISTRY.get(flow)
            if handler:
                logger.info("HANDLER : %s", handler.__name__ if handler else None)
                try:
                    return await handler(
                        phone,
                        msg,
                        session,
                        self.cases_service,
                    )
                except Exception:
                    logger.exception("Flow crashed")
                    raise

            clear(phone)
            logger.info("FLOW=%s", session.get("flow") if session else None)
            logger.info("STEP=%s", session.get("step") if session else None)
            return main_menu()

        # ── Start new flow ───────────────────────────────────
        flow_name = MENU_MAP.get(msg_lower)
        if flow_name:
            starter = START_REGISTRY.get(flow_name)
            if starter:
                return await starter(phone, cases_service=self.cases_service)

        # ── Non-flow actions ─────────────────────────────────
        if msg_lower in ("2", "today hearings"):
            return await handle_today_hearings(self.calendar_service)
        if msg_lower in ("3", "month hearings"):
            return await handle_month_hearings(self.calendar_service)
        if msg_lower in ("4", "upcoming"):
            return await handle_upcoming_hearings(self.calendar_service)
        if msg_lower in ("9", "dashboard"):
            return await handle_dashboard(self.dashboard_service, self.current_user)

        return main_menu()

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
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.post(
                    self.api_url,
                    headers=headers,
                    json=payload
                )
                r.raise_for_status()
                return True

        except Exception:
            logger.exception("Failed sending list")
            return False