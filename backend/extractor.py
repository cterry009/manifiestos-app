"""Extracción de campos de Manifiestos Electrónicos de Carga (RNDC - Colombia).

Los manifiestos son un formato estandarizado por el Ministerio de Transporte, así que
aunque el software que los genera varía entre empresas de transporte, las etiquetas de
cada campo (FECHA DE EXPEDICIÓN, ORIGEN DEL VIAJE, VALOR TOTAL A PAGAR, etc.) se repiten.
Por eso la extracción se hace por expresiones regulares ancladas a esas etiquetas, con
fallbacks genéricos cuando el layout exacto cambia. Los PDF de este sistema suelen tener
una codificación de fuente que reemplaza tildes/ñ por "?", por lo que las expresiones
regulares evitan depender de esos caracteres.

Cuando el PDF no trae una capa de texto seleccionable (foto/escaneo), se usa OCR
(Tesseract, español) como respaldo antes de aplicar las mismas expresiones regulares.
"""
import io
import os
import re
import shutil
from datetime import datetime
from typing import Optional

import pdfplumber
import pytesseract
from PIL import Image

try:
    import fitz  # PyMuPDF
except ImportError:  # pragma: no cover - fitz is a hard dependency in requirements.txt
    fitz = None

DATE_RE = r'(\d{4}[/-]\d{1,2}[/-]\d{1,2}|\d{1,2}[/-]\d{1,2}[/-]\d{4})'
MONEY_RE = r'\$?\s*([\d.,]+)'
MIN_TEXT_LENGTH = 200
OCR_DPI = 300

# Ubicaciones típicas del instalador de Tesseract en Windows. Si el binario no
# aparece en PATH (algo fácil de olvidar al reiniciar el backend en local, o si
# Windows tarda en propagar un cambio de PATH a procesos ya corriendo), se
# busca aquí como respaldo en vez de fallar. TESSERACT_CMD permite forzar una
# ruta específica si hace falta. En Docker/Linux, apt instala tesseract en el
# PATH del sistema y esta búsqueda ni se activa (shutil.which ya lo encuentra).
_WINDOWS_FALLBACK_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]


def _configure_tesseract_binary():
    override = os.environ.get("TESSERACT_CMD")
    if override:
        pytesseract.pytesseract.tesseract_cmd = override
        return
    if shutil.which("tesseract"):
        return
    for path in _WINDOWS_FALLBACK_PATHS:
        if os.path.isfile(path):
            pytesseract.pytesseract.tesseract_cmd = path
            return


_configure_tesseract_binary()


def _search(pattern: str, text: str, flags=re.IGNORECASE | re.MULTILINE):
    m = re.search(pattern, text, flags)
    return m.groups() if m else None


def _money_to_float(raw: Optional[str]) -> Optional[float]:
    """Convierte un monto de texto a float, aceptando tanto el estilo
    estadounidense (1,234,567.89 — coma de miles, punto decimal) como el
    latino/colombiano (1.234.567,89 — punto de miles, coma decimal), o
    cualquiera de los dos usado solo como separador de miles sin parte
    decimal (1,234,567 o 1.234.567), que es lo más común en estos PDF."""
    if not raw:
        return None
    raw = raw.strip()
    has_comma, has_dot = ',' in raw, '.' in raw

    if has_comma and has_dot:
        # El separador que aparece de último es el decimal; el otro es de miles.
        if raw.rfind(',') > raw.rfind('.'):
            cleaned = raw.replace('.', '').replace(',', '.')
        else:
            cleaned = raw.replace(',', '')
    elif has_comma or has_dot:
        sep = ',' if has_comma else '.'
        parts = raw.split(sep)
        # Un solo separador con 1-2 dígitos después: es decimal. Si no
        # (varios separadores, o 3 dígitos después = agrupación de miles),
        # se trata como separador de miles y se elimina.
        if len(parts) == 2 and len(parts[1]) in (1, 2):
            cleaned = raw.replace(sep, '.')
        else:
            cleaned = raw.replace(sep, '')
    else:
        cleaned = raw

    try:
        return float(cleaned)
    except ValueError:
        try:
            return float(re.sub(r'[^\d.]', '', raw))
        except ValueError:
            return None


_SPANISH_MONTHS = {
    'ene': '01', 'feb': '02', 'mar': '03', 'abr': '04', 'may': '05', 'jun': '06',
    'jul': '07', 'ago': '08', 'set': '09', 'sep': '09', 'oct': '10', 'nov': '11', 'dic': '12',
}


def _normalize_date(raw: Optional[str]) -> Optional[str]:
    """Acepta AAAA/MM/DD, DD/MM/AAAA (distinto software usa uno u otro) y
    AAAA/mes-abreviado/DD (ej. 2026/feb/14). Siempre devuelve AAAA-MM-DD."""
    if not raw:
        return None
    raw = raw.strip().replace('-', '/')

    m = re.match(r'^(\d{4})/([a-záéíóú]{3,4})\.?/(\d{1,2})$', raw, re.IGNORECASE)
    if m:
        year, month_name, day = m.groups()
        month = _SPANISH_MONTHS.get(month_name.lower()[:3])
        if month:
            return f'{year}-{month}-{int(day):02d}'

    parts = raw.split('/')
    if len(parts) == 3:
        if len(parts[0]) == 4:
            year, month, day = parts
        elif len(parts[2]) == 4:
            day, month, year = parts
        else:
            return raw
        try:
            return datetime(int(year), int(month), int(day)).strftime('%Y-%m-%d')
        except ValueError:
            return raw

    return raw


LOCATION_RE = r'([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ0-9 .\'-]{1,60}\([A-ZÁÉÍÓÚÑ0-9 .\'-]{2,40}\))'


def _extract_origen_destino(text: str):
    row = _search(
        DATE_RE + r'\s+' + DATE_RE + r'\s+\d{2}:\d{2}:\d{2}\s+\d+\s+\S+\s+(.+?\))\s+(.+\))\s*$',
        text,
    )
    if row:
        return row[2], row[3]

    matches = re.findall(LOCATION_RE, text)
    if len(matches) >= 2:
        return matches[0].strip(), matches[1].strip()
    return None, None


def _group_words_by_gap(words: list, gap_threshold: float = 25.0) -> list:
    """Agrupa palabras (ya con posición x0/x1) en frases: un salto horizontal
    mayor al esperado entre una palabra y la siguiente indica que empieza una
    columna distinta, no que la frase continúa."""
    groups: list = []
    current: list = []
    prev_x1 = None
    for w in sorted(words, key=lambda w: w['x0']):
        if prev_x1 is not None and w['x0'] - prev_x1 > gap_threshold:
            if current:
                groups.append(current)
            current = []
        current.append(w)
        prev_x1 = w['x1']
    if current:
        groups.append(current)
    return [' '.join(w['text'] for w in g) for g in groups]


def _find_consecutive_words(words: list, tokens: list, max_gap: float = 15.0) -> Optional[list]:
    """Busca `tokens` como palabras consecutivas en la misma línea (misma
    posición vertical, sin saltos horizontales grandes entre ellas)."""
    lowered = [t.lower() for t in tokens]
    for i in range(len(words) - len(tokens) + 1):
        if words[i]['text'].lower() != lowered[0]:
            continue
        candidate = [words[i]]
        ok = True
        for j in range(1, len(tokens)):
            nxt, prev = words[i + j], candidate[-1]
            if (nxt['text'].lower() != lowered[j] or abs(nxt['top'] - prev['top']) > 3
                    or nxt['x0'] - prev['x1'] > max_gap):
                ok = False
                break
            candidate.append(nxt)
        if ok:
            return candidate
    return None


_HEADER_NOISE_WORDS = {'origen', 'destino', 'viaje', 'municipio', 'minicipio', 'intermedio', 'final', 'del'}


def _value_below_header(words: list, header_tokens: list, x_tolerance: float = 15.0, row_gap_max: float = 25.0) -> Optional[str]:
    """Encuentra el valor alineado bajo un encabezado de columna (mismo rango
    horizontal aproximado, más un margen), en la primera fila que aparece
    justo debajo — el layout más común en los manifiestos RNDC (encabezado en
    una fila, valores en la siguiente)."""
    header = _find_consecutive_words(words, header_tokens)
    if not header:
        return None
    header_top = header[0]['top']
    x0 = min(w['x0'] for w in header) - x_tolerance
    x1 = max(w['x1'] for w in header) + x_tolerance

    below = [w for w in words if header_top + 2 < w['top'] < header_top + row_gap_max]
    if not below:
        return None
    value_top = min(w['top'] for w in below)
    row_words = sorted(
        [w for w in below if abs(w['top'] - value_top) <= 3.0 and x0 <= w['x0'] <= x1],
        key=lambda w: w['x0'],
    )
    text = ' '.join(w['text'] for w in row_words).strip()
    return text or None


def _extract_origen_destino_positional(pdf_path: str):
    """Respaldo geométrico para cuando origen/destino no aparecen en un
    patrón de texto reconocible. Prueba todas las páginas (algunos
    manifiestos vienen en un PDF con varias páginas de otros documentos
    mezclados, y el manifiesto real no siempre es la primera) y dos layouts:

    1. Encabezado "ORIGEN DEL VIAJE" / "DESTINO DEL VIAJE" en una fila, con
       los valores alineados por columna justo en la fila de abajo (el más
       común, igual que el resto de campos del formato RNDC).
    2. La etiqueta y los dos valores en la MISMA fila (ej. "Origen del Viaje
       puerto gaitan mosquera"), sin ninguna marca que los separe más que el
       espacio en blanco entre columnas — se usa solo si el layout 1 no
       aplica, y se descarta si lo que sigue a la etiqueta es más texto de
       encabezado (para no confundir "MINICIPIO INTERMEDIO DESTINO DEL
       VIAJE" con valores reales)."""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                words = page.extract_words()
                if not words:
                    continue

                origen = _value_below_header(words, ['Origen', 'del', 'Viaje'], x_tolerance=30.0)
                destino = _value_below_header(words, ['Destino', 'del', 'Viaje'], x_tolerance=30.0)
                if origen or destino:
                    return origen, destino

                label = _find_consecutive_words(words, ['Origen', 'del', 'Viaje'])
                if label:
                    row_top = label[-1]['top']
                    label_x1 = label[-1]['x1']
                    same_line = [w for w in words if abs(w['top'] - row_top) <= 3.0 and w['x0'] > label_x1 + 5]
                    if same_line and not any(w['text'].lower() in _HEADER_NOISE_WORDS for w in same_line):
                        phrases = _group_words_by_gap(same_line)
                        if len(phrases) >= 2:
                            return phrases[0].strip(), phrases[-1].strip()
                        if len(phrases) == 1:
                            return phrases[0].strip(), None
    except Exception:
        pass
    return None, None


def _extract_name_after_header(text: str, header_pattern: str) -> Optional[str]:
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if re.search(header_pattern, line, re.IGNORECASE):
            if i + 1 < len(lines):
                value_line = lines[i + 1]
                m = re.match(r'\s*([A-ZÁÉÍÓÚÑ?][A-ZÁÉÍÓÚÑ?\'.\- ]+?)\s+\d{5,12}\b', value_line, re.IGNORECASE)
                if m:
                    return re.sub(r'\s+', ' ', m.group(1)).strip()
            break
    return None


def _extract_empresa(text: str) -> Optional[str]:
    # Camino principal: el pie de firma digital, el punto más limpio cuando existe.
    m = _search(r'firmado\s+digitalmente\s+por\s+la\s+empresa\s+(.+?)\s+Firma', text)
    if m:
        return m[0].strip()
    # Respaldo 1: el nombre de la empresa en su propia línea, justo antes del NIT.
    m = re.search(r'^([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ0-9 .,&\'-]{2,80})\s*$\n\s*NIT:?', text, re.IGNORECASE | re.MULTILINE)
    if m:
        return m.group(1).strip()
    # Respaldo 2: nombre de empresa y NIT en la misma línea (algunos formatos
    # mezclan el texto legal del pie de página en la misma línea que el
    # nombre cuando hay varias columnas, así que no siempre queda solo).
    m = re.search(r'^([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ0-9 .,&\'-]{2,60}?)\s+NIT:?\s*[\d.\-]+', text, re.IGNORECASE | re.MULTILINE)
    if m:
        return m.group(1).strip()
    return None


def _extract_soat(text: str):
    # Orden A: PLACA MARCA ... COMPAÑIA POLIZA FECHA (formato de referencia
    # original). Ancla en la placa y exige un número fijo de columnas antes,
    # así que solo aplica cuando el layout coincide exactamente.
    row = _search(
        r'^([A-Z]{3}\d{3,4})\s+\S+\s+\S+\s+\S+\s+\d+\s+\d+\s+(.+?)\s+(\d+)\s+' + DATE_RE + r'\s*$',
        text,
    )
    if row:
        _placa, compania, poliza, fecha = row
        return compania.strip(), poliza, _normalize_date(fecha)

    # Orden B: POLIZA COMPAÑIA FECHA, sin importar cuántas columnas hay antes
    # (varía entre software de distintas empresas transportadoras) — se ancla
    # solo en la combinación número-de-póliza + nombre + fecha al final de la
    # fila, que es estable entre formatos.
    row = _search(
        r'(\d{6,20})\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ .&\'-]{3,45}?)\s+' + DATE_RE + r'\s*$',
        text,
    )
    if row:
        poliza, compania, fecha = row
        return compania.strip(), poliza, _normalize_date(fecha)

    return None, None, None


def _extract_soat_positional(pdf_path: str):
    """Respaldo geométrico para el SOAT, para layouts donde el nombre de la
    aseguradora viene pegado a un prefijo tipo NIT ("8600370136-Mundial De
    Seguros"), o hay un número extra sin encabezado propio junto a la póliza,
    que rompen cualquier patrón de texto fijo. Se alinean los valores por
    columna contra los encabezados "...SEGUROS SOAT", "No.POLIZA" y
    "F.Vencimiento", igual que con origen/destino."""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                words = page.extract_words()
                if not words:
                    continue

                compania = _value_below_header(words, ['Seguros', 'SOAT'], x_tolerance=50.0)
                poliza = _value_below_header(words, ['No.POLIZA'], x_tolerance=25.0)
                vencimiento = _value_below_header(words, ['F.Vencimiento'], x_tolerance=15.0)

                if not (compania or poliza or vencimiento):
                    continue

                if compania:
                    # quita un posible prefijo tipo NIT pegado al nombre ("8600370136-Mundial De Seguros")
                    compania = re.sub(r'^\d[\d.\-]*-\s*', '', compania).strip() or None
                if poliza:
                    m = re.match(r'\D*(\d{5,15})', poliza)
                    poliza = m.group(1) if m else None
                if vencimiento:
                    m = re.search(DATE_RE, vencimiento)
                    vencimiento = _normalize_date(m.group(1)) if m else None

                return compania, poliza, vencimiento
    except Exception:
        pass
    return None, None, None


_LOCAL_TESSDATA_DIR = os.path.join(os.path.dirname(__file__), 'tessdata')

# Palabras que siempre aparecen en un manifiesto RNDC real. Sirven para saber
# cuál de las 4 rotaciones (0/90/180/270) es la correcta: se prueba un recorte
# barato en cada una y se cuenta cuántas de estas palabras aparecen. Es más
# confiable que el detector de orientación (OSD) integrado de Tesseract, que en
# fotos ruidosas (sello, huella, QR, ligera inclinación) falla igual que el
# reconocimiento de página completa.
_ORIENTATION_KEYWORDS = [
    'MANIFIESTO', 'CONDUCTOR', 'PLACA', 'DESTINO', 'ORIGEN', 'VALOR', 'FECHA',
    'VEHICULO', 'DOCUMENTO', 'DIRECCION', 'TELEFONO', 'CARGA', 'IDENTIFICACION',
    'AUTORIZACION', 'TITULAR', 'MARCA', 'EMPRESA',
]

# Cuadrícula usada para el OCR por mosaicos: se parte la imagen en filas x
# columnas (con superposición para no cortar palabras justo en el borde) y se
# hace OCR de cada trozo por separado. Fotos grandes y "ruidosas" (huella,
# sello, QR, ligera inclinación) suelen hacer que el análisis de página
# completa de Tesseract no encuentre ningún bloque de texto, aunque un recorte
# pequeño de la misma imagen sí se lea bien — así que se ataca en pedazos.
_TILE_ROWS = 4
_TILE_COLS = 2
_TILE_OVERLAP = 0.08


def _tesseract_config() -> str:
    prefix = os.environ.get('TESSDATA_PREFIX')
    if not prefix and os.path.isfile(os.path.join(_LOCAL_TESSDATA_DIR, 'spa.traineddata')):
        prefix = _LOCAL_TESSDATA_DIR
    return f'--tessdata-dir {prefix}' if prefix else ''


def _ocr_text(image: Image.Image, config: str, psm: Optional[int] = None) -> str:
    full_config = f'{config} --psm {psm}' if psm else config
    try:
        return pytesseract.image_to_string(image, lang='spa', config=full_config)
    except Exception as exc:
        raise RuntimeError(f'Motor OCR (Tesseract) no disponible o falló: {exc}')


def _orientation_score(text: str) -> int:
    upper = text.upper()
    return sum(upper.count(kw) for kw in _ORIENTATION_KEYWORDS)


def _detect_rotation(image: Image.Image, config: str) -> int:
    """Prueba las 4 rotaciones con un recorte central barato y devuelve el
    ángulo que produce más coincidencias de palabras clave del formato RNDC."""
    best_angle, best_score = 0, -1
    for angle in (0, 90, 180, 270):
        rotated = image.rotate(-angle, expand=True) if angle else image
        w, h = rotated.size
        crop = rotated.crop((int(w * 0.1), int(h * 0.35), int(w * 0.6), int(h * 0.55)))
        try:
            text = _ocr_text(crop, config, psm=6)
        except RuntimeError:
            text = ''
        score = _orientation_score(text)
        if score > best_score:
            best_angle, best_score = angle, score
    return best_angle


def _tiled_ocr(image: Image.Image, config: str) -> str:
    """OCR por mosaicos: recorre la imagen en una cuadrícula con superposición
    y concatena el texto de cada trozo. Respaldo para fotos donde el OCR de
    página completa no encuentra nada."""
    w, h = image.size
    tile_h, tile_w = h / _TILE_ROWS, w / _TILE_COLS
    parts = []
    for r in range(_TILE_ROWS):
        for c in range(_TILE_COLS):
            y0 = max(0, int(r * tile_h - tile_h * _TILE_OVERLAP))
            y1 = min(h, int((r + 1) * tile_h + tile_h * _TILE_OVERLAP))
            x0 = max(0, int(c * tile_w - tile_w * _TILE_OVERLAP))
            x1 = min(w, int((c + 1) * tile_w + tile_w * _TILE_OVERLAP))
            tile = image.crop((x0, y0, x1, y1))
            parts.append(_ocr_text(tile, config, psm=6))
    return '\n'.join(parts)


def ocr_image(image: Image.Image) -> str:
    """OCR de una sola imagen ya en memoria (páginas de PDF escaneado, o una
    foto subida directamente). Corrige automáticamente la orientación y, si el
    intento de página completa no encuentra suficiente texto, recurre a OCR
    por mosaicos antes de rendirse."""
    if image.mode != 'RGB':
        image = image.convert('RGB')

    config = _tesseract_config()
    angle = _detect_rotation(image, config)
    if angle:
        image = image.rotate(-angle, expand=True)

    text = _ocr_text(image, config)
    if len(text.strip()) >= MIN_TEXT_LENGTH:
        return text

    tiled = _tiled_ocr(image, config)
    return tiled if len(tiled.strip()) > len(text.strip()) else text


def ocr_pdf(pdf_path: str) -> str:
    """Rasteriza cada página del PDF y aplica OCR en español. Usado como respaldo
    cuando el PDF no tiene texto seleccionable (escaneo/foto)."""
    if fitz is None:
        raise RuntimeError('PyMuPDF no está instalado; no se puede hacer OCR')

    try:
        doc = fitz.open(pdf_path)
    except Exception as exc:
        raise RuntimeError(f'No se pudo abrir el PDF para OCR: {exc}')

    zoom = OCR_DPI / 72
    matrix = fitz.Matrix(zoom, zoom)
    parts = []
    try:
        for page in doc:
            pix = page.get_pixmap(matrix=matrix)
            image = Image.open(io.BytesIO(pix.tobytes('png')))
            parts.append(ocr_image(image))
    finally:
        doc.close()
    return '\n'.join(parts)


def ocr_image_file(image_path: str) -> str:
    """OCR de una imagen subida directamente (JPG/PNG/etc, sin pasar por PDF)."""
    with Image.open(image_path) as image:
        image.load()
        return ocr_image(image)


def _normalize_ocr_text(text: str) -> str:
    lines = [re.sub(r'[ \t]+', ' ', line).strip() for line in text.splitlines()]
    return '\n'.join(line for line in lines if line)


def extract_text_from_pdf(pdf_path: str) -> str:
    parts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ''
            parts.append(page_text)
    text = '\n'.join(parts)

    if len(text.strip()) < MIN_TEXT_LENGTH:
        ocr_text = _normalize_ocr_text(ocr_pdf(pdf_path))
        if len(ocr_text.strip()) > len(text.strip()):
            return ocr_text

    return text


def extract_fields(text: str) -> dict:
    # Algunos generadores de PDF parten el número de manifiesto con un espacio
    # de por medio por cómo quedan alineadas las columnas (ej. "10 190217" en
    # vez de "10190217"), así que se tolera un espacio y se quita al final.
    # El espacio opcional en el número de manifiesto NO debe cruzar líneas —
    # si no, engancha el siguiente dato de otra columna (ej. un teléfono que
    # queda justo debajo por cómo se ajustan las columnas en algunos PDF).
    manifiesto_no = _search(r'Manifiesto:?\s*(\d+(?:[ \t]\d+)?)', text)
    nit = _search(r'\bNit:?\s*([\d.\-]+)', text)
    empresa = _extract_empresa(text)
    fecha_expedicion = (
        _search(r'^' + DATE_RE + r'\s+' + DATE_RE + r'\s+\d{2}:\d{2}:\d{2}\s+\d+\s+\S+', text)
        or _search(r'Fecha\s+(?:de\s+)?Expedici[oó?]n:?\s+(\d{4}/[a-zA-Z]{3,4}\.?/\d{1,2})', text)
        or _search(r'Fecha\s+(?:de\s+)?Expedici[oó?]n:?\s+' + DATE_RE, text)
        or _search(r'Fecha\s+(?:de\s+)?Expedici[oó?]n\b[^\n\d]*\n\s*' + DATE_RE, text)
    )
    autorizacion = _search(r'Autorizaci[oó?]n:?\s*(\d+)', text)

    origen, destino = _extract_origen_destino(text)

    # Entre la etiqueta y la cifra a veces se cuela texto de una columna
    # vecina (ej. "VALOR ANTICIPO DESTINATARIO\n$45.220", donde "DESTINATARIO"
    # es la etiqueta de OTRA columna que quedó pegada por cómo se mezclan las
    # columnas al extraer texto plano) — se tolera un salto acotado de texto
    # de por medio en vez de exigir la cifra pegada a la etiqueta.
    LABEL_GAP = r'[\s\S]{0,40}?'
    valor_total = (
        _search(r'VALOR\s+TOTAL\s+A\s+PAGAR' + LABEL_GAP + MONEY_RE, text)
        or _search(r'VALOR\s+TOTAL\s+DEL\s+VIAJE' + LABEL_GAP + MONEY_RE, text)
    )
    valor_anticipo = _search(r'VALOR\s+ANTICIPO' + LABEL_GAP + MONEY_RE, text)
    saldo = _search(r'SALDO\s+A\s+PAGAR' + LABEL_GAP + MONEY_RE, text)
    valor_neto = _search(r'VALOR\s+NETO\s+A\s+PAGAR' + LABEL_GAP + MONEY_RE, text)

    placa = _search(r'\b([A-Z]{3}\d{3,4})\b', text, re.MULTILINE)

    conductor = (
        _extract_name_after_header(text, r'^CONDUCTOR\s+DOCUMENTO\s+IDENTIFICACI')
        or _extract_name_after_header(text, r'^CONDUCTOR\s+DOCUMENTO\b')
    )
    titular = (
        _extract_name_after_header(text, r'^TITULAR\s+MANIFIESTO\s+DOCUMENTO\s+IDENTIFICACI')
        or _extract_name_after_header(text, r'^TITULAR\s+(?:DEL\s+)?MANIFIESTO\s+DOCUMENTO\b')
    )

    soat_compania, soat_poliza, soat_vencimiento = _extract_soat(text)

    return {
        'manifiesto_no': manifiesto_no[0].replace(' ', '') if manifiesto_no else None,
        'nit_empresa': nit[0] if nit else None,
        'empresa': empresa,
        'autorizacion': autorizacion[0] if autorizacion else None,
        'fecha_expedicion': _normalize_date(fecha_expedicion[0]) if fecha_expedicion else None,
        'origen': origen,
        'destino': destino,
        'valor_total': _money_to_float(valor_total[0]) if valor_total else None,
        'valor_anticipo': _money_to_float(valor_anticipo[0]) if valor_anticipo else None,
        'valor_neto': _money_to_float(valor_neto[0]) if valor_neto else None,
        'saldo_a_pagar': _money_to_float(saldo[0]) if saldo else None,
        'placa': placa[0] if placa else None,
        'conductor': conductor,
        'titular': titular,
        'soat_compania': soat_compania,
        'soat_poliza': soat_poliza,
        'soat_vencimiento': soat_vencimiento,
    }


def extract_from_pdf(pdf_path: str) -> dict:
    text = extract_text_from_pdf(pdf_path)
    fields = extract_fields(text)

    if not fields['origen'] and not fields['destino']:
        origen, destino = _extract_origen_destino_positional(pdf_path)
        fields['origen'] = origen or fields['origen']
        fields['destino'] = destino or fields['destino']

    if not fields['soat_compania'] and not fields['soat_poliza'] and not fields['soat_vencimiento']:
        compania, poliza, vencimiento = _extract_soat_positional(pdf_path)
        fields['soat_compania'] = compania or fields['soat_compania']
        fields['soat_poliza'] = poliza or fields['soat_poliza']
        fields['soat_vencimiento'] = vencimiento or fields['soat_vencimiento']

    fields['raw_text_len'] = len(text)
    return fields


def extract_from_image(image_path: str) -> dict:
    """Igual que extract_from_pdf, pero para una foto/imagen del manifiesto
    subida directamente (sin envolver en un PDF)."""
    text = _normalize_ocr_text(ocr_image_file(image_path))
    fields = extract_fields(text)
    fields['raw_text_len'] = len(text)
    return fields
