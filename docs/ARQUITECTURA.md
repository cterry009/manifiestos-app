# Arquitectura

Resumen de cómo está construida la app: qué hace cada módulo, cómo viajan los
datos y por qué se tomaron ciertas decisiones. Para correrla, ver
[INSTALACION.md](INSTALACION.md).

## Vista general

```mermaid
flowchart LR
    U[Navegador / PWA<br>React + Vite] -->|/api/... con cookie de sesión| M[main.py<br>FastAPI]
    W[WhatsApp Cloud API] -->|webhook| M
    M --> A[auth.py<br>sesiones y contraseñas]
    M --> S[manifiesto_service.py<br>ingesta compartida]
    S --> X[extractor.py<br>texto + OCR + regex RNDC]
    S --> D[(db.py<br>SQLite)]
    A --> D
    M --> E[excel_export.py<br>Excel con pandas]
    M --> WA[whatsapp.py<br>envío de respuestas]
    M -. cada día .-> SOAT[Alertas de SOAT<br>APScheduler]
    SOAT --> D
    SOAT --> WA
```

Todo corre en **un solo contenedor**: el backend sirve la API en `/api/*` y el
frontend ya compilado como archivos estáticos. La base de datos es un archivo
SQLite en un volumen (`/app/data`).

## Backend (`backend/`)

| Módulo | Qué hace |
|---|---|
| `main.py` | Define la API (FastAPI), el webhook de WhatsApp y el programador diario de alertas de SOAT. Sirve el frontend compilado. |
| `auth.py` | Login por sesión: hash de contraseñas con bcrypt, cookie `httponly`, creación del admin inicial desde variables de entorno. |
| `manifiesto_service.py` | Un único camino de ingesta para la web y para WhatsApp: guarda el archivo temporal, extrae los campos, revisa duplicados y guarda. |
| `extractor.py` | Saca el texto del PDF (pdfplumber/PyMuPDF). Si no hay texto o es una foto, hace OCR con Tesseract: corrige la rotación y, si hace falta, lee por mosaicos. Luego extrae los campos con expresiones regulares ancladas a las etiquetas estándar del RNDC. |
| `db.py` | Esquema y consultas SQLite: manifiestos, usuarios y sesiones; filtros por fecha, reporte por conductor y placa, y SOAT por vencer. Migraciones aditivas (solo agrega columnas). |
| `excel_export.py` | Genera el Excel con la hoja de detalle y la de acumulado mensual. |
| `whatsapp.py` | Cliente de WhatsApp Cloud API: descarga los archivos recibidos y envía respuestas y alertas. |
| `create_user.py` | Script de línea de comandos para crear usuarios o cambiar contraseñas. |

### Flujo de un manifiesto

1. **Entrada.** PDF o foto (JPG, PNG, WEBP…) desde la web (`POST /api/manifiestos/upload`) o por WhatsApp (webhook).
2. **Texto.** Si el PDF tiene texto seleccionable, se usa directo; si no, OCR en español con detección de rotación (0/90/180/270°) y OCR por mosaicos como respaldo.
3. **Campos.** `extract_fields()` busca número de manifiesto, NIT, empresa, autorización, fecha, origen y destino, valores, placa, conductor, titular y SOAT. Normaliza montos (`1.234.567` o `1,234,567`) y fechas a `AAAA-MM-DD`.
4. **Duplicados.** Si ya existe ese número de manifiesto, la web pregunta si forzar el guardado; WhatsApp responde explicando el conflicto y no guarda nada.
5. **Guardado y revisión.** Queda en SQLite. Los campos que no se reconocieron se corrigen a mano en la misma pantalla.
6. **Salida.** Dashboard con filtros, reporte por conductor y placa, acumulado mensual y exportación a Excel.

## API

Todas las rutas, salvo login y el webhook, exigen sesión iniciada.

| Método | Ruta | Uso |
|---|---|---|
| POST | `/api/auth/login` | Inicia sesión (pone la cookie) |
| POST | `/api/auth/logout` | Cierra sesión |
| GET | `/api/auth/me` | Usuario actual |
| POST | `/api/manifiestos/upload?force=` | Sube un PDF o foto y lo procesa |
| GET | `/api/manifiestos` | Lista con filtros por fecha |
| GET | `/api/manifiestos/report` | Totales por conductor y placa |
| GET | `/api/manifiestos/alertas/soat?dias=30` | SOAT vencidos o por vencer |
| PUT | `/api/manifiestos/{id}` | Corrige campos |
| DELETE | `/api/manifiestos/{id}` | Borra un manifiesto |
| GET | `/api/manifiestos/export/excel` | Descarga el Excel |
| GET / POST | `/api/whatsapp/webhook` | Verificación y mensajes de WhatsApp |

## Base de datos (SQLite)

| Tabla | Contenido |
|---|---|
| `manifiestos` | Un registro por manifiesto: archivo original, número, NIT, empresa, autorización, fecha, origen, destino, valores, placa, conductor, titular y datos del SOAT |
| `usuarios` | Usuario y hash de la contraseña |
| `sesiones` | Token de sesión, usuario y vencimiento |

## Frontend (`frontend/`)

React + TypeScript + Vite, instalable como PWA.

| Archivo | Qué hace |
|---|---|
| `src/App.tsx` | Revisa la sesión, maneja filtros y recarga los datos |
| `src/api.ts` | Llamadas a la API (siempre con `credentials: 'include'`) |
| `src/components/Login.tsx` | Pantalla de inicio de sesión |
| `src/components/UploadPanel.tsx` | Subida de archivos y manejo de duplicados |
| `src/components/ManifiestoFieldsEditor.tsx` | Corrección manual de campos |
| `src/components/Dashboard.tsx` | Tabla, acumulado mensual y alertas de SOAT |
| `src/components/Reporte.tsx` | Reporte por conductor y placa |

## Decisiones de diseño

- **Expresiones regulares en vez de un modelo de IA.** Las etiquetas del RNDC son las mismas sin importar qué software generó el PDF, así que la extracción es determinista, no necesita internet ni claves de API y no tiene costo por documento.
- **Un solo contenedor y SQLite.** Para un equipo de 1 a 3 personas es más simple de desplegar y respaldar que un servidor de base de datos aparte.
- **Ingesta compartida.** La web y WhatsApp pasan por `procesar_documento()`, así que ambos caminos dan siempre el mismo resultado.
- **Guardar aunque falten campos.** Una foto mala no bota error: se guarda lo que se pudo leer y el resto se completa a mano.
- **Migraciones aditivas.** `db.py` solo agrega columnas nuevas, así una base vieja sigue funcionando sin herramientas de migración.

## Pruebas y CI

- `backend/tests/` prueba la normalización de montos y fechas y la extracción de campos sobre texto de ejemplo (16 casos, sin PDFs ni Tesseract).
- `.github/workflows/ci.yml` corre esas pruebas, el lint (`oxlint`) y el build del frontend en cada push.
