## 1. OCR fallback

- [x] 1.1 Add `pytesseract` + `pymupdf` to `backend/requirements.txt`
- [x] 1.2 In `extractor.py`, add `ocr_pdf(pdf_path)` rendering each page via PyMuPDF at 300 DPI and running `pytesseract.image_to_string(image, lang='spa')`, honoring `TESSDATA_PREFIX` env var if set
- [x] 1.3 In `extract_text_from_pdf`, if the `pdfplumber` text is shorter than a threshold (200 chars), fall back to `ocr_pdf` and use that text instead
- [x] 1.4 Normalize OCR text whitespace before passing to `extract_fields` (collapse repeated spaces, keep line breaks)
- [x] 1.5 Wrap OCR invocation in a try/except that raises a clear, distinct error message if Tesseract is not available

## 2. SOAT fields: extraction, storage, editing

- [x] 2.1 Add SOAT regex extraction to `extractor.py` (compañía, póliza, fecha de vencimiento) as additional fields in `extract_fields()`
- [x] 2.2 Add `soat_compania`, `soat_poliza`, `soat_vencimiento` columns to `db.py` (`FIELDS` list + `SCHEMA` + an additive migration in `init_db()` using `PRAGMA table_info` to add columns only if missing)
- [x] 2.3 Add the three SOAT fields to `ManifiestoIn` in `main.py`
- [x] 2.4 Add the three SOAT fields to `EDITABLE_FIELDS`/`FIELD_LABELS` in `ManifiestoFieldsEditor.tsx` and `Manifiesto`/`ManifiestoEditable` types in `types.ts`

## 3. SOAT alerts: backend

- [x] 3.1 Add `soat_expirando(dias)` in `db.py`: per-placa, most recent manifiesto's `soat_vencimiento`, filtered to within `dias` (including already expired), with days-remaining computed
- [x] 3.2 Add `GET /api/manifiestos/alertas/soat?dias=30` endpoint in `main.py`
- [x] 3.3 Add `apscheduler` to `backend/requirements.txt`; wire a daily job in `main.py` (guarded by `WHATSAPP_ACCESS_TOKEN`/`WHATSAPP_ADMIN_NUMBER` env vars) that calls the same alert query and sends a WhatsApp message if there are results

## 4. SOAT alerts: frontend

- [x] 4.1 Add `getSoatAlertas()` to `api.ts`
- [x] 4.2 Add a dismissible-per-session banner to `Dashboard.tsx` showing placas with SOAT expiring soon and days remaining, only rendered when the list is non-empty

## 5. Shared intake service

- [x] 5.1 Create `backend/manifiesto_service.py` with `procesar_pdf(pdf_bytes, archivo_original, force=False) -> ManifiestoResult` (extract, duplicate-check, insert-or-conflict), extracted out of the upload endpoint's current inline logic
- [x] 5.2 Update `POST /api/manifiestos/upload` in `main.py` to call `manifiesto_service.procesar_pdf`, preserving its existing request/response/409 contract exactly

## 6. WhatsApp webhook: infrastructure

- [x] 6.1 Create `backend/whatsapp.py` with `send_whatsapp_message(to, text)` (Graph API `POST /{PHONE_NUMBER_ID}/messages`) and `download_whatsapp_media(media_id) -> bytes` (Graph API two-step media fetch), reading `WHATSAPP_ACCESS_TOKEN`/`WHATSAPP_PHONE_NUMBER_ID` from env vars
- [x] 6.2 Add `GET /api/whatsapp/webhook` in `main.py` implementing the verification handshake against `WHATSAPP_VERIFY_TOKEN`
- [x] 6.3 Add `POST /api/whatsapp/webhook` in `main.py`: parse Meta's webhook payload shape, extract document messages, download the PDF, call `manifiesto_service.procesar_pdf`, and reply via `send_whatsapp_message` with a summary or duplicate-conflict message
- [x] 6.4 Handle non-PDF attachments and extraction failures in the webhook handler with a friendly reply instead of a raised exception

## 7. Documentation

- [x] 7.1 Document required env vars (`WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_ADMIN_NUMBER`) and the manual Meta setup steps in `README.md`
- [x] 7.2 Add `tesseract-ocr` and `tesseract-ocr-spa` to the `Dockerfile`'s system package install

## 8. Verification

- [x] 8.1 Type-check frontend (`npx tsc --noEmit`)
- [x] 8.2 Unit-test SOAT regex extraction against the real sample manifiesto (expect MUNDIAL DE SEGUROS / 89655472 / 2026-06-17)
- [x] 8.3 Test OCR fallback by rasterizing the sample PDF to a flattened image-only PDF and confirming extraction still recovers the known fields
- [x] 8.4 Test the WhatsApp webhook verification handshake (GET) and message intake (POST) with a synthetic Meta-shaped payload, including the duplicate-conflict reply path
- [x] 8.5 Confirm `GET /api/manifiestos/alertas/soat` returns the seeded manifiesto when its SOAT date is forced within the window, and confirm the Dashboard banner renders it
- [x] 8.6 Confirm normal (non-WhatsApp, non-OCR) upload flow is unaffected end to end in the browser preview
