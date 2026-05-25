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
        try:
            payload = await request.json()
        except Exception:
            raise HTTPException(400, "Invalid JSON payload")

        # Extract message
        try:
            entry = payload.get("entry", [{}])[0]
            change = entry.get("changes", [{}])[0]
            value = change.get("value", {})
            messages = value.get("messages", [])
            
            if not messages:
                return JSONResponse({"status": "ignored"})
                
            phone = messages[0].get("from")
            
            # 🔍 Check if it's a button/list reply
            if messages[0].get("type") == "interactive":
                interactive = messages[0].get("interactive", {})
                if interactive.get("type") == "button_reply":
                    message_text = interactive["button_reply"]["id"]  # e.g., "confirm_yes"
                elif interactive.get("type") == "list_reply":
                    message_text = interactive["list_reply"]["id"]  # e.g., "add_case"
                else:
                    message_text = ""
            else:
                # Regular text message
                message_text = messages[0].get("text", {}).get("body", "")
                
        except Exception:
            raise HTTPException(400, "Malformed webhook payload")

        if not phone:
            raise HTTPException(400, "Missing sender phone")
        
        phone = phone.replace("whatsapp:", "").strip()

        # Process message
        reply_payload = await whatsapp_service.handle_message(
            phone=phone,
            message=message_text,
        )

        # Send reply
        if reply_payload:
            await whatsapp_service.send_message_to_user(
                to_phone=phone,
                message_payload=reply_payload
            )

        return JSONResponse({"status": "received"})
    
    