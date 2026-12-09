# manifiestos-app — Planteamiento del proyecto

**Repositorio:** `personal/manifiestos-app` (`cterry009`) · **Versión:** 1.0 · **Fecha:** 2026-12-09

## 1. Motivación y problema
El procesamiento manual de Manifiestos Electrónicos de Carga (RNDC, Ministerio de Transporte) en PDF o fotografía genera errores de captura, demoras en acumulados mensuales y olvidos de vencimientos de SOAT. `manifiestos-app` resuelve la digitalización local en una PWA instalable sin depender de claves externas de IA.

## 2. Objetivos específicos
- **OE1:** Extraer automáticamente campos estándar del RNDC (fecha, manifiesto, autorización, origen/destino, empresa, NIT, placa, conductor, titular y valores) mediante expresiones regulares ancladas y `pdfplumber`.
- **OE2:** Soportar PDFs escaneados y fotos (JPG/PNG/WEBP) con **Tesseract OCR** en español incluyendo autodetección de rotación (`90°/180°/270°`) y OCR por mosaicos como respaldo ante ruido visual, permitiendo edición manual cuando un campo sale borroso.
- **OE3:** Calcular acumulado mensual, exportar a Excel, alertar sobre SOAT vencido o próximo a vencer (30 días) e integrar bot opcional de WhatsApp.
- **OE4:** Desplegar stack reproducible (**FastAPI + SQLite + React/TypeScript/Vite + Docker / Fly.io**) verificado por `pytest` y CI.

## 3. Alcance y reproducibilidad
```bash
cp .env.example .env
docker compose up --build
cd backend && python -m pytest tests
```
