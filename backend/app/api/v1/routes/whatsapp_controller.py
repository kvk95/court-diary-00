# app/whatsapp/webhook.py

from fastapi import HTTPException, Depends, Request
from fastapi.responses import JSONResponse

from app.core.config import settings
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
        if mode == "subscribe" and token == settings.META_VALIDATE_TOKEN and challenge:  # ← Use YOUR verify token
            return int(challenge)  # Return the challenge as integer
        else:
            from fastapi import HTTPException
            raise HTTPException(status_code=403, detail="Verification failed")

    @BaseController.get("/hi", summary="Health check")
    async def hi(self):
        return self.success(result="hi")
    
    @BaseController.post("/whatsapp", summary="WhatsApp webhook")
    async def whatsapp_webhook(
        self,
        request: Request,
        whatsapp_service: WhatsAppService = Depends(get_whatsapp_service_webhook),
    ):
        # ✅ 1. Meta sends JSON, not form data
        try:
            payload = await request.json()
        except Exception:
            raise HTTPException(400, "Invalid JSON payload")

        # ✅ 2. Safely extract phone & message from Meta's nested structure
        try:
            entry = payload.get("entry", [{}])[0]
            change = entry.get("changes", [{}])[0]
            value = change.get("value", {})
            messages = value.get("messages", [])
            
            if not messages:
                # Could be a status update, ignore safely
                return JSONResponse({"status": "ignored"})
                
            msg = messages[0]

            phone = msg.get("from")

            message_text = ""

            # Plain text message
            if msg.get("type") == "text":
                message_text = msg.get("text", {}).get("body", "").strip()

            # Reply Button
            elif "interactive" in msg and msg["interactive"]["type"] == "button_reply":
                message_text = msg["interactive"]["button_reply"]["id"]

            # List selection
            elif "interactive" in msg and msg["interactive"]["type"] == "list_reply":
                message_text = msg["interactive"]["list_reply"]["id"]

            else:
                # logger.warning("Unsupported WhatsApp message: %s", msg)
                return JSONResponse({"status": "ignored"})
            
        except Exception:
            raise HTTPException(400, "Malformed webhook payload")

        # ✅ 3. Clean phone number
        if not phone:
            raise HTTPException(400, "Missing sender phone")
        phone = phone.replace("whatsapp:", "").strip()

        # ✅ 4. Process logic & get reply
        whatsapp_response = await whatsapp_service.handle_message(
            phone=phone,
            message=message_text,
        )

        # ✅ 5. SEND REPLY BACK TO USER (Outbound Graph API call)
        if whatsapp_response:
            await whatsapp_service.send_response(
                to_phone=phone,
                response=whatsapp_response
            )

        # ✅ 6. Acknowledge receipt to Meta (MUST return 200 within 15s)
        return JSONResponse({"status": "received"})
    
    