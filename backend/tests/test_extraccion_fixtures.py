"""Pruebas de extracción de campos sobre textos de ejemplo anonimizados.

Cada caso vive en `fixtures/<nombre>.txt` junto a su `<nombre>.expected.json`
con los campos esperados (solo se comparan las claves presentes en el JSON).
"""
import json
from pathlib import Path

import pytest

from extractor import extract_fields

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize(
    "nombre",
    [
        pytest.param("nativo", id="nativo"),
        pytest.param("ocr_ruidoso", id="ocr_ruidoso"),
        pytest.param(
            "tildes_corruptas",
            id="tildes_corruptas",
            marks=pytest.mark.xfail(
                reason=(
                    "Limitación real: LOCATION_RE no admite '?' en el nombre ni en "
                    "el código, así que los municipios con tildes/ñ corruptas por la "
                    "codificación de la fuente no se detectan y origen/destino quedan "
                    "en None."
                ),
                strict=False,
            ),
        ),
    ],
)
def test_extraccion_fixtures(nombre):
    texto = (FIXTURES / f"{nombre}.txt").read_text(encoding="utf-8")
    esperado = json.loads((FIXTURES / f"{nombre}.expected.json").read_text(encoding="utf-8"))
    resultado = extract_fields(texto)
    for campo, valor in esperado.items():
        assert resultado.get(campo) == valor, f"{nombre}: campo {campo!r}"
