# Manifiestos de Carga — App

Web app (funciona como PWA instalable desde el celular) para subir Manifiestos
Electrónicos de Carga en PDF, extraer automáticamente sus datos, verlos en un
dashboard con acumulado mensual, y exportarlos a Excel.

[![CI](https://github.com/cterry009/manifiestos-app/actions/workflows/ci.yml/badge.svg)](https://github.com/cterry009/manifiestos-app/actions/workflows/ci.yml)

**Stack:** FastAPI · SQLite · pdfplumber + Tesseract (OCR) · React + TypeScript + Vite (PWA) · Docker · Fly.io

## Arranque rápido

```bash
cp .env.example .env        # y cambia ADMIN_PASSWORD
docker compose up --build
```

Abre `http://localhost:8000`. Para desarrollo sin Docker, despliegue en la nube y el bot de WhatsApp, ver **[docs/INSTALACION.md](docs/INSTALACION.md)**.

## Documentación

| Documento | Contenido |
|---|---|
| [docs/index.html](docs/index.html) | Página de presentación con el diagrama interactivo |
| [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) | Módulos, flujo de datos, API, base de datos y decisiones de diseño |
| [docs/INSTALACION.md](docs/INSTALACION.md) | Local, Docker, Fly.io / Railway / Render, login y WhatsApp |
| [CHANGELOG.md](CHANGELOG.md) | Historial de versiones |

## Qué extrae de cada PDF

- Fecha de expedición, número de manifiesto, autorización
- Origen y destino del viaje
- Empresa, NIT, placa, conductor, titular
- Valor total, valor anticipo, valor neto, saldo a pagar

La extracción usa expresiones regulares ancladas a las etiquetas estándar del
RNDC (Ministerio de Transporte), que son las mismas sin importar qué software
usó cada empresa transportadora para generar el PDF. Si algún campo no se
reconoce (formato muy distinto, PDF escaneado como imagen, etc.), queda vacío
y se puede corregir a mano en la misma pantalla antes de guardar — no depende
de internet ni de ninguna clave de API.

**Limitación conocida:** algunos PDF de este sistema usan una fuente que
reemplaza tildes/ñ por "?" (por ejemplo "RADICACI?N"). Es un problema del PDF
original, no de la extracción; revisa esos campos si aparecen así.

**PDFs escaneados o fotografiados, y fotos sueltas (JPG/PNG/WEBP):** si el
archivo no tiene una capa de texto seleccionable (o es directamente una foto,
subida por la app o enviada por WhatsApp), la app hace OCR automáticamente
(Tesseract, español) antes de extraer los campos — no hay que hacer nada
distinto al subirlo. Además:

- **Corrige la orientación sola.** Si la foto quedó girada 90°/180°/270°, la
  app prueba las 4 rotaciones y detecta cuál es la correcta antes de leer el
  contenido — no hay que enderezar la foto a mano.
- **OCR por mosaicos como respaldo.** Fotos con mucho ruido visual (sello,
  huella, código QR, pliegues del papel, poca luz) a veces hacen que el
  reconocimiento de página completa no encuentre nada; en ese caso la app
  parte la imagen en pedazos y hace OCR de cada uno por separado, lo que
  recupera mucho más contenido que un intento de página completa.
- **Aun así, una foto de mala calidad puede no capturar todos los campos**
  (sobre todo si una zona salió borrosa o con brillo). Eso ya no bota un
  error — el manifiesto se guarda con lo que sí pudo leer, y el resto se
  completa a mano en la misma pantalla, igual que con cualquier campo no
  reconocido.

## Alertas de SOAT

La app también extrae aseguradora, número de póliza y fecha de vencimiento del
SOAT. En el Dashboard aparece un aviso cuando alguna placa tiene el SOAT
vencido o por vencer en los próximos 30 días. Si además configuras WhatsApp
(ver abajo), se envía automáticamente un mensaje diario con esa misma alerta
al número administrador — sin WhatsApp configurado, el aviso solo se ve en el
Dashboard.

El bot de WhatsApp (opcional) recibe manifiestos por chat y envía estas alertas; su configuración está en [docs/INSTALACION.md](docs/INSTALACION.md#bot-de-whatsapp).

## Acumulado mensual

El dashboard y el Excel exportado incluyen una hoja "Acumulado Mensual" que
agrupa todos los manifiestos por mes (del día 1 al 30/31), sumando cantidad de
viajes, valor total y valor anticipo.

## Pruebas

```bash
cd backend
pip install -r requirements.txt pytest
python -m pytest tests
```

GitHub Actions corre estas pruebas, el lint y el build del frontend en cada push.

## Licencia

[MIT](LICENSE)
