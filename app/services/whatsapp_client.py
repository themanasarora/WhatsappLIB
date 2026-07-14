import logging
from typing import Protocol

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

_GRAPH_API_VERSION = "v21.0"


class WhatsAppClient(Protocol):
    def send_text(self, to_phone: str, text: str) -> None: ...


class ConsoleClient:
    """Used when WhatsApp Cloud API credentials aren't configured.

    Prints the outbound message instead of sending it, so the rest of the
    system is fully exercisable without a Meta developer account.
    """

    def send_text(self, to_phone: str, text: str) -> None:
        logger.info("WhatsApp (console mode) -> %s:\n%s", to_phone, text)
        print(f"\n[WhatsApp -> {to_phone}]\n{text}\n")


class MetaCloudClient:
    def __init__(self, access_token: str, phone_number_id: str) -> None:
        self._access_token = access_token
        self._phone_number_id = phone_number_id
        self._base_url = f"https://graph.facebook.com/{_GRAPH_API_VERSION}/{phone_number_id}/messages"

    def send_text(self, to_phone: str, text: str) -> None:
        payload = {
            "messaging_product": "whatsapp",
            "to": to_phone,
            "type": "text",
            "text": {"body": text},
        }
        headers = {"Authorization": f"Bearer {self._access_token}"}
        try:
            response = httpx.post(self._base_url, json=payload, headers=headers, timeout=10)
            response.raise_for_status()
        except httpx.HTTPError:
            logger.exception("Failed to send WhatsApp message to %s", to_phone)


def get_whatsapp_client() -> WhatsAppClient:
    if settings.whatsapp_configured:
        return MetaCloudClient(settings.whatsapp_access_token, settings.whatsapp_phone_number_id)
    return ConsoleClient()
