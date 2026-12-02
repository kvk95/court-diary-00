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
    ListRow,
    ListSection,
    ResponseType,
    WhatsAppResponse,
)
from app.whatsapp.ui.ids import NavigationId
from app.whatsapp.ui.menus import Menus
from app.whatsapp.ui.navigation import Navigation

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

        # ─────────────────────────────────────────────
        # 2. Check active session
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

        # Every interactive step should offer a visible route back to the
        # main menu. Keep this at the outbound boundary so legacy and new
        # handlers receive the same behaviour without changing each flow.
        menu_button = Navigation.menu()

        match response.response_type:

            case ResponseType.TEXT:
                # Convert plain-text prompts into a one-button interactive
                # message. MENU remains available as a typed global command.
                return await self.send_buttons(
                    to_phone,
                    WhatsAppResponse(
                        response_type=ResponseType.BUTTONS,
                        text=response.text,
                        buttons=[menu_button],
                    ),
                )

            case ResponseType.BUTTONS:
                buttons = list(response.buttons)
                if not any(b.id == NavigationId.MENU for b in buttons):
                    if len(buttons) < 3:
                        buttons.append(menu_button)
                        response = WhatsAppResponse(
                            response_type=ResponseType.BUTTONS,
                            text=response.text,
                            buttons=buttons,
                        )
                        return await self.send_buttons(to_phone, response)

                    # Preserve all existing choices when the three-button
                    # WhatsApp limit is already used; send MENU separately.
                    sent = await self.send_buttons(to_phone, response)
                    if not sent:
                        return False
                    return await self.send_buttons(
                        to_phone,
                        WhatsAppResponse(
                            response_type=ResponseType.BUTTONS,
                            text="You can return to the main menu at any time.",
                            buttons=[menu_button],
                        ),
                    )

                return await self.send_buttons(to_phone, response)

            case ResponseType.LIST:
                # Put Main Menu inside the list itself instead of sending a
                # second "Need to leave this screen?" message. WhatsApp allows
                # at most 10 rows across all sections. If the list is already
                # full, keep every business choice and show a typed MENU hint.
                sections = [
                    ListSection(title=section.title, rows=list(section.rows))
                    for section in response.sections
                ]
                row_count = sum(len(section.rows) for section in sections)

                if row_count < 10:
                    menu_row = ListRow(
                        id=NavigationId.MENU,
                        title="🏠 Main Menu",
                        description="Return to the main menu",
                    )
                    if sections:
                        sections[-1].rows.append(menu_row)
                    else:
                        sections.append(
                            ListSection(title="Navigation", rows=[menu_row])
                        )
                    list_text = response.text
                else:
                    list_text = (
                        f"{response.text}\n\nType MENU at any time to return to the main menu."
                    )

                return await self.send_list(
                    to_phone,
                    WhatsAppResponse(
                        response_type=ResponseType.LIST,
                        text=list_text,
                        button_text=response.button_text,
                        sections=sections,
                    ),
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