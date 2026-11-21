"""Pruebas del extractor de campos de manifiestos (RNDC).

Trabajan sobre texto ya extraído, así que no necesitan PDFs, Tesseract
ni la base de datos. Correr desde backend/:  python -m pytest tests
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from extractor import _money_to_float, _normalize_date, extract_fields  # noqa: E402


@pytest.mark.parametrize(
    "raw, esperado",
    [
        ("1.234.567", 1234567.0),      # punto de miles (lo más común en estos PDF)
        ("1,234,567", 1234567.0),      # coma de miles
        ("1.234.567,89", 1234567.89),  # estilo colombiano con decimales
        ("1,234,567.89", 1234567.89),  # estilo estadounidense con decimales
        ("45.220", 45220.0),           # 3 dígitos tras el punto = miles, no decimal
        ("12,5", 12.5),                # 1-2 dígitos tras el separador = decimal
        ("", None),
        (None, None),
    ],
)
def test_money_to_float(raw, esperado):
    assert _money_to_float(raw) == esperado


@pytest.mark.parametrize(
    "raw, esperado",
    [
        ("2026/03/07", "2026-03-07"),
        ("07/03/2026", "2026-03-07"),
        ("2026-3-7", "2026-03-07"),
        ("2026/feb/14", "2026-02-14"),
        ("2026/sep./01", "2026-09-01"),
        (None, None),
    ],
)
def test_normalize_date(raw, esperado):
    assert _normalize_date(raw) == esperado


TEXTO_MANIFIESTO = """
TRANSPORTES EJEMPLO S.A.S.
Nit: 900.123.456-7
Manifiesto: 10 190217
Autorización: 556677
Fecha de Expedición: 2026/03/07
VALOR TOTAL DEL VIAJE $1.250.000
VALOR ANTICIPO DESTINATARIO
$450.000
SALDO A PAGAR $800.000
Placa ABC123
"""


def test_extract_fields_texto_basico():
    campos = extract_fields(TEXTO_MANIFIESTO)
    assert campos["manifiesto_no"] == "10190217"  # tolera el espacio de columnas
    assert campos["nit_empresa"] == "900.123.456-7"
    assert campos["autorizacion"] == "556677"
    assert campos["fecha_expedicion"] == "2026-03-07"
    assert campos["valor_total"] == 1250000.0
    assert campos["valor_anticipo"] == 450000.0  # aunque haya texto de otra columna en medio
    assert campos["saldo_a_pagar"] == 800000.0
    assert campos["placa"] == "ABC123"


def test_extract_fields_texto_vacio_no_revienta():
    campos = extract_fields("")
    assert campos["manifiesto_no"] is None
    assert campos["valor_total"] is None
