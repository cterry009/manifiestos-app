"""Integración con WhatsApp Cloud API (Meta), usada para recibir manifiestos
por WhatsApp y para enviar alertas de SOAT.

Requiere que el usuario haya creado su propia app en Meta for Developers,
verificado un número de WhatsApp Business y generado un token de acceso —
ese proceso de configuración no lo puede hacer un asistente automatizado.
Ver README.md para los pasos manuales exactos.

Variables de entorno usadas:
- WHATSAPP_ACCESS_TOKEN: token de acceso de la app de Meta
- WHATSAPP_PHONE_NUMBER_ID: id del número de WhatsApp Business
- WHATSAPP_VERIFY_TOKEN: token propio elegido para el handshake del webhook
- WHATSAPP_ADMIN_NUMBER: número (con indicativo, sin '+') que recibe alertas de SOAT
"""
import os
from typing import Optional

import httpx

GRAPH_API_VERSION = "v20.0"
GRAPH_API_BASE = f"https://graph.facebook.com/{GRAPH_API_VERSION}"


def _access_token() -> Optional[str]:
    return os.environ.get("WHATSAPP_ACCESS_TOKEN")


def _phone_number_id() -> Optional[str]:
    return os.environ.get("WHATSAPP_PHONE_NUMBER_ID")


def verify_token() -> Optional[str]:
    return os.environ.get("WHATSAPP_VERIFY_TOKEN")


def admin_number() -> Optional[str]:
    return os.environ.get("WHATSAPP_ADMIN_NUMBER")


def is_configured() -> bool:
    return bool(_access_token() and _phone_number_id())


def send_whatsapp_message(to: str, text: str) -> None:
    if not is_configured():
        raise RuntimeError(
            "WhatsApp no está configurado (faltan WHATSAPP_ACCESS_TOKEN / WHATSAPP_PHONE_NUMBER_ID)"
        )
    url = f"{GRAPH_API_BASE}/{_phone_number_id()}/messages"
    headers = {"Authorization": f"Bearer {_access_token()}"}
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text},
    }
    with httpx.Client(timeout=15) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()


def download_whatsapp_media(media_id: str) -> bytes:
    if not is_configured():
        raise RuntimeError("WhatsApp no está configurado")
    headers = {"Authorization": f"Bearer {_access_token()}"}
    with httpx.Client(timeout=30) as client:
        meta_resp = client.get(f"{GRAPH_API_BASE}/{media_id}", headers=headers)
        meta_resp.raise_for_status()
        media_url = meta_resp.json()["url"]
        file_resp = client.get(media_url, headers=headers)
        file_resp.raise_for_status()
        return file_resp.content


_IMAGE_EXT_BY_MIME = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def parse_incoming_documents(payload: dict) -> list[dict]:
    """Devuelve una lista de {from, media_id, mime_type, filename} por cada
    mensaje de tipo documento O foto presente en un payload de webhook de
    Meta — un conductor puede mandar el manifiesto como PDF adjunto o como
    una foto directa desde la cámara/galería (mensaje tipo 'image')."""
    results = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for message in value.get("messages", []):
                msg_type = message.get("type")
                if msg_type == "document":
                    doc = message.get("document", {})
                    results.append({
                        "from": message.get("from"),
                        "media_id": doc.get("id"),
                        "mime_type": doc.get("mime_type"),
                        "filename": doc.get("filename") or "manifiesto.pdf",
                    })
                elif msg_type == "image":
                    img = message.get("image", {})
                    mime_type = img.get("mime_type", "image/jpeg")
                    ext = _IMAGE_EXT_BY_MIME.get(mime_type, ".jpg")
                    results.append({
                        "from": message.get("from"),
                        "media_id": img.get("id"),
                        "mime_type": mime_type,
                        "filename": f"foto{ext}",
                    })
    return results
