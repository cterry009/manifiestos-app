## Why

The three highest-impact gaps identified after the previous iteration are: manifests still have to be manually opened and uploaded through the app even though they arrive by WhatsApp in the first place; a truck's SOAT (mandatory insurance) can expire without anyone noticing until it's too late to renew in time; and manifests that come in as scanned photos or badly-exported PDFs (no selectable text layer) silently fail extraction today. All three were flagged as the next-highest-value additions after the dashboard management features shipped.

## What Changes

- Add a WhatsApp webhook (Meta WhatsApp Cloud API) that receives a PDF sent to the business number, runs it through the existing extraction + duplicate-detection pipeline, saves it, and replies with a confirmation summary — no app needed for the common case.
- Add SOAT expiration fields (compañía, número de póliza, fecha de vencimiento) to extraction, storage, and the manifest editor, plus a "SOAT por vencer" alert surfaced in the Dashboard and (when WhatsApp is configured) pushed proactively via a daily WhatsApp message.
- Add an OCR fallback: when a PDF has no usable text layer (scanned image or broken export), rasterize its pages and run OCR (Tesseract, Spanish) before applying the same field-extraction regexes.

## Capabilities

### New Capabilities
- `whatsapp-intake`: receiving a manifiesto PDF via WhatsApp, processing it through the existing extraction/duplicate pipeline, and replying with a result summary
- `soat-alerts`: extracting SOAT fields from the manifiesto and surfacing/pushing alerts for policies expiring soon
- `ocr-fallback`: falling back to OCR text extraction when a PDF has no usable embedded text layer

### Modified Capabilities
(none — no existing requirement's behavior changes; SOAT fields are additive to the existing editable-field set used by `manifiesto-editing`, not a change to how editing itself works)

## Impact

- Backend (`backend/extractor.py`): add SOAT field regexes; add an OCR fallback path used when extracted text is too short, and route both paths through the same `extract_fields()` parser so downstream code is unaffected.
- Backend (`backend/db.py`, `backend/main.py`): new `soat_compania`, `soat_poliza`, `soat_vencimiento` columns (additive schema migration, no data loss); a shared `manifiesto_service.py` used by both the HTTP upload endpoint and the new WhatsApp webhook so extraction/duplicate-check/save logic isn't duplicated; a new `GET /api/manifiestos/alertas/soat` endpoint; a new `/api/whatsapp/webhook` GET (verification) and POST (message intake) endpoint; an in-process daily scheduler (APScheduler) that checks SOAT alerts and sends a WhatsApp message to a configured admin number, only if WhatsApp credentials are configured.
- Frontend (`frontend/src/components/Dashboard.tsx`, `ManifiestoFieldsEditor.tsx`): SOAT fields added to the shared editor; a SOAT alert banner on the Dashboard.
- New system/runtime dependency: Tesseract OCR (with Spanish language data) must be present wherever the backend runs — installed locally via winget for this dev machine, added to the Docker image via `apt-get install tesseract-ocr tesseract-ocr-spa` for deployment.
- New external dependency: a Meta WhatsApp Business Cloud API app, phone number, and access token. **This requires the user to create a Meta for Developers account, verify a WhatsApp Business phone number, and generate an access token/verify token — none of that can be done by the assistant.** The code will be built and testable against the documented webhook payload shape without live credentials; going live requires the user to complete that setup and set the resulting environment variables.
- Conversational duplicate-confirmation over WhatsApp (replying "sí" to force-save a duplicate) is explicitly out of scope for this change — a duplicate detected via WhatsApp intake is reported back to the sender with instructions to resolve it from the web app, not auto-saved or reply-driven.
