# app/whatsapp/handler.py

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

logger = logging.getLogger(__name__)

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
        self.api_url = settings.META_BASE_URL

    async def handle_message(self, phone: str, message: str) -> dict:
        """Returns interactive message payload instead of plain text"""
        msg = message.strip().lower()

        # ── Global reset ─────────────────────────────────────
        if msg in _GLOBAL_COMMANDS:
            clear(phone)
            return main_menu()  # Returns dict, not string

        session = get(phone)

        # ── Active flow ─────────────────────────────────────
        if session:
            flow = session.get("flow", "")
            handler = FLOW_REGISTRY.get(flow)
            if handler:
                result = await handler(phone, msg, session, self.cases_service)
                # If flow returns string, wrap it in text message
                if isinstance(result, str):
                    return {"type": "text", "body": {"text": result}}
                return result

            clear(phone)
            return main_menu()

        # ── Start new flow ───────────────────────────────────
        flow_name = MENU_MAP.get(msg)
        if flow_name:
            starter = START_REGISTRY.get(flow_name)
            if starter:
                result = await starter(phone)
                if isinstance(result, str):
                    return {"type": "text", "body": {"text": result}}
                return result

        # ── Non-flow actions ─────────────────────────────────
        # For now, return text messages for these
        # You can upgrade them to interactive later
        return {"type": "text", "body": {"text": main_menu()}}

    async def send_message_to_user(self, to_phone: str, message_payload: dict) -> bool:
        """Sends interactive or text message via Meta Graph API"""
        headers = {
            "Authorization": f"Bearer {settings.META_ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }

        # Build payload based on message type
        if message_payload.get("type") == "interactive":
            payload = {
                "messaging_product": "whatsapp",
                "to": to_phone,
                "type": "interactive",
                "interactive": message_payload
            }
        elif message_payload.get("type") == "text":
            payload = {
                "messaging_product": "whatsapp",
                "to": to_phone,
                "type": "text",
                "text": message_payload.get("body", {})
            }
        else:
            # Backward compatibility: assume it's an interactive payload
            payload = {
                "messaging_product": "whatsapp",
                "to": to_phone,
                "type": "interactive",
                "interactive": message_payload
            }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(self.api_url, headers=headers, json=payload)
                response.raise_for_status()
                logger.info(f"✅ Sent WhatsApp message to {to_phone}")
                return True
        except httpx.HTTPStatusError as e:
            logger.error(f"❌ Meta API Error: {e.response.status_code} | {e.response.text}")
            return False
        except Exception as e:
            logger.error(f"❌ Failed to send WhatsApp message: {e}")
            return False