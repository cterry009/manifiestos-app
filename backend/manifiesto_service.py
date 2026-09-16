"""Lógica de ingesta compartida entre la subida desde la web y el webhook de
WhatsApp, para que ambos caminos generen exactamente el mismo resultado.

Acepta tanto PDF como fotos/imágenes sueltas (JPG, PNG, WEBP) del manifiesto —
útil porque muchos conductores envían una foto directa, no un PDF."""
import os
import tempfile

import db
from extractor import extract_from_image, extract_from_pdf

IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tiff'}


class DuplicadoError(Exception):
    def __init__(self, existing: dict, nuevos_campos: dict):
        self.existing = existing
        self.nuevos_campos = nuevos_campos
        super().__init__("Ya existe un manifiesto con este número")


def is_supported_filename(filename: str) -> bool:
    ext = os.path.splitext(filename.lower())[1]
    return ext == '.pdf' or ext in IMAGE_EXTENSIONS


def procesar_documento(file_bytes: bytes, archivo_original: str, force: bool = False) -> dict:
    """Extrae los campos de un PDF o imagen de manifiesto y lo guarda.

    Lanza DuplicadoError si ya existe un manifiesto con el mismo número y
    force=False. Cualquier otro error de extracción se propaga tal cual para
    que cada caller (HTTP upload, webhook de WhatsApp) decida cómo reportarlo.
    """
    ext = os.path.splitext(archivo_original.lower())[1]
    is_image = ext in IMAGE_EXTENSIONS
    suffix = ext if (ext == '.pdf' or is_image) else '.pdf'

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        fields = extract_from_image(tmp_path) if is_image else extract_from_pdf(tmp_path)
    finally:
        os.unlink(tmp_path)

    fields.pop("raw_text_len", None)
    fields["archivo_original"] = archivo_original

    if not force:
        existing = db.find_by_manifiesto_no(fields.get("manifiesto_no"))
        if existing:
            raise DuplicadoError(existing, fields)

    new_id = db.insert_manifiesto(fields)
    return db.get_manifiesto(new_id)
