# app/whatsapp/webhook.py

from fastapi import HTTPException, Depends, Request
from fastapi.responses import PlainTextResponse

from app.api.v1.routes.base.base_controller import BaseController
from app.dependencies import (
    get_whatsapp_service_webhook,
)
from app.whatsapp.handler import WhatsAppService


class WhatsAppController(BaseController):
    CONTROLLER_NAME = "webhook"

    @BaseController.get("/whatsapp")
    async def whatsapp_webhook_verify(
        self,
        request: Request):
        """
        Meta will send a GET request to verify the webhook
        """
        
        # Get query parameters
        mode = request.query_params.get("hub.mode")
        token = request.query_params.get("hub.verify_token")
        challenge = request.query_params.get("hub.challenge")
        
        # Check if mode and token are correct
        if mode == "subscribe" and token == "?cGHd?F;]$+xGh=w_5jP^]xS^9%%jHrO" and challenge:  # ← Use YOUR verify token
            return int(challenge)  # Return the challenge as integer
        else:
            from fastapi import HTTPException
            raise HTTPException(status_code=403, detail="Verification failed")

    @BaseController.get("/hi", summary="Health check")
    async def hi(self):
        return self.success(result="hi")

    @BaseController.post("/whatsapp", summary="WhatsApp webhook (Twilio)")
    async def whatsapp_webhook(
        self,
        request: Request,
        whatsapp_service: WhatsAppService = Depends(get_whatsapp_service_webhook),
    ):
        data = await request.form()

        phone = data.get("From")
        message = data.get("Body")

        if not isinstance(phone, str) or not phone:
            raise HTTPException(400, "Missing or invalid 'From'")
        if not isinstance(message, str):
            message = message.strip() if isinstance(message, str) else ""

        phone = phone.replace("whatsapp:", "").strip()

        reply = await whatsapp_service.handle_message(
            phone=phone,
            message=message,
        )

        return PlainTextResponse(reply)