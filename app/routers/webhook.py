import logging

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.services import conversation
from app.services.whatsapp_client import get_whatsapp_client

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/webhook")
def verify_webhook(request: Request) -> Response:
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge", "")

    if mode == "subscribe" and token == settings.whatsapp_verify_token:
        return Response(content=challenge, media_type="text/plain")
    return Response(status_code=403)


@router.post("/webhook")
async def receive_webhook(request: Request, db: Session = Depends(get_db)) -> dict:
    payload = await request.json()
    client = get_whatsapp_client()

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            messages = value.get("messages", [])
            if not messages:
                continue

            contacts = {c["wa_id"]: c.get("profile", {}).get("name") for c in value.get("contacts", [])}

            for message in messages:
                if message.get("type") != "text":
                    continue
                phone_number = message.get("from")
                text = message.get("text", {}).get("body", "")
                display_name = contacts.get(phone_number)

                try:
                    reply = conversation.handle_message(db, phone_number, display_name, text)
                except Exception:
                    logger.exception("Failed to process inbound message from %s", phone_number)
                    reply = "Sorry, something went wrong processing your message. Please try again."

                client.send_text(phone_number, reply)

    return {"status": "ok"}
