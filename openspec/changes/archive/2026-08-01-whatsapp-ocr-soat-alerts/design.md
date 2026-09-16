## Context

The backend is a single FastAPI process with SQLite storage. PDF extraction is a pure function (`extract_from_pdf` → `extract_fields`) that only understands PDFs with an embedded text layer, produced via `pdfplumber`. The only intake path today is `POST /api/manifiestos/upload`, called from the browser. There is no background/scheduled job infrastructure, no outbound HTTP integration, and no OCR capability.

## Goals / Non-Goals

**Goals:**
- Let a manifiesto PDF sent to a WhatsApp Business number be processed automatically, with zero difference in the resulting stored record compared to uploading through the app.
- Capture SOAT compañía/póliza/vencimiento and surface an actionable "expiring soon" alert, both in-app and (optionally) pushed via WhatsApp.
- Recover extraction for scanned/photographed manifests via OCR, transparently — the caller of `extract_from_pdf` should not need to know whether OCR was used.

**Non-Goals:**
- Conversational WhatsApp flows (button replies, confirming duplicates by texting back) — out of scope per proposal.md.
- Per-driver or per-vehicle WhatsApp recipients for alerts — v1 sends to a single configured admin number.
- OCR quality tuning beyond Tesseract's default Spanish model (no custom-trained model, no image pre-processing beyond a reasonable render DPI).
- Authentication — still out of scope, carried over from the previous change.

## Decisions

- **WhatsApp provider: Meta WhatsApp Cloud API directly, not a BSP like Twilio.** For a "receive a document, reply with a summary" use case, a third-party BSP adds a paid middleman layer with no functional benefit — Meta's Cloud API is free for this volume of conversations, is the source Twilio itself re-sells, and is the standard choice for exactly this integration shape. Trade-off: initial setup (Meta Business verification, phone number) is more manual than a Twilio sandbox, but that's a one-time setup cost paid once regardless of provider.
- **Shared processing logic.** Extract the "given PDF bytes + originating label, extract fields, check duplicate, insert-or-report-conflict" logic out of the `POST /api/manifiestos/upload` handler into `backend/manifiesto_service.py`, used by both the HTTP upload endpoint and the WhatsApp webhook handler. Avoids the two intake paths drifting apart.
- **OCR fallback is triggered by text length, not file inspection.** After the normal `pdfplumber` text extraction, if the resulting text is under a threshold (e.g. 200 characters), treat the PDF as image-only and re-render+OCR it. Alternative considered: always OCR PDFs and compare — rejected as needlessly slow (OCR is much slower than text extraction) for the common case of a normal text PDF.
- **OCR rendering via PyMuPDF (`fitz`), not `pdf2image`.** PyMuPDF is a self-contained Python wheel with no external Poppler binary to install; `pdf2image` would add a second native dependency alongside Tesseract. Pages are rendered at 300 DPI (a practical balance of OCR accuracy vs. speed for A4/letter manifest scans) to PNG, then passed to `pytesseract.image_to_string(lang='spa')`.
- **OCR'd text is fed through the exact same `extract_fields()` regex parser used for text-layer PDFs**, not a separate OCR-specific parser. Keeps one source of truth for field patterns; OCR text is normalized (whitespace collapse) before matching since OCR line breaks are less reliable than `pdfplumber`'s layout-aware extraction.
- **Tesseract is a system dependency, not a Python package.** `pytesseract` only wraps the `tesseract` binary. Installed via `winget install UB-Mannheim.TesseractOCR` for local dev (already done); the Spanish language file (`spa.traineddata`) is not bundled by that installer and was fetched separately from the official `tesseract-ocr/tessdata_fast` repo into a project-local `backend/tessdata/` folder (since the system `Program Files` tessdata folder isn't writable without elevation) — the code points Tesseract at this folder via the `TESSDATA_PREFIX` environment variable when set, falling back to the system default otherwise. In Docker, `apt-get install tesseract-ocr tesseract-ocr-spa` installs both the binary and the Spanish data into the standard system location, so no `TESSDATA_PREFIX` override is needed there.
- **SOAT alert delivery is two-layered:** (1) always computed on-demand via `GET /api/manifiestos/alertas/soat?dias=30`, shown as a Dashboard banner — works with zero external configuration; (2) additionally, if `WHATSAPP_ACCESS_TOKEN` and `WHATSAPP_ADMIN_NUMBER` are set, an in-process APScheduler job runs once a day and pushes the same alert list as a WhatsApp text message. The in-app banner is not gated on WhatsApp being configured, so the feature has value on day one even before WhatsApp setup is complete.
- **SOAT alert grouping is per-placa, using the most recent manifiesto for that placa.** A vehicle's SOAT date can change between manifests (renewal); alerting on every historical manifiesto row would repeat the same vehicle. `GROUP BY placa` taking `MAX(fecha_expedicion)` avoids duplicate/stale alerts.
- **WhatsApp webhook auth:** the `GET` verification handshake checks `hub.verify_token` against `WHATSAPP_VERIFY_TOKEN`; the `POST` handler does not currently verify Meta's `X-Hub-Signature-256` HMAC (left as a documented follow-up, see Risks) since the webhook URL itself is not discoverable/guessable and the worst case of an unsigned request is a spoofed manifiesto upload, not data exposure.

## Risks / Trade-offs

- [Risk] WhatsApp integration cannot be end-to-end tested without real Meta credentials, which the assistant cannot provision → Mitigation: the webhook handler is tested against a synthetic payload shaped exactly like Meta's documented webhook JSON, and outbound Graph API calls are isolated in one function (`send_whatsapp_message`) that's easy to point at a mock in tests and swap to live credentials later.
- [Risk] OCR accuracy on low-quality photos may still miss fields → Mitigation: OCR'd manifiestos land in the same "review and correct" UI as any other upload; nothing is silently wrong, worst case is more manual correction, same as today's behavior for any bad extraction.
- [Risk] Webhook POST is unauthenticated beyond knowing the URL → Mitigation: documented as a follow-up (verify `X-Hub-Signature-256`); acceptable for v1 given the low sensitivity of "someone can submit a fake manifiesto," which is already possible today by anyone with the app URL.
- [Trade-off] Tesseract as a system binary means local dev setup is heavier than a pure-pip project — accepted because there's no pure-Python OCR engine with comparable Spanish accuracy.
- [Risk] APScheduler runs in-process, so the daily SOAT check only fires while the backend process is running continuously → acceptable for a single-instance deployment (this app's target scale); would need an external cron/Cloud Scheduler if ever split into multiple replicas.

## Migration Plan

- Additive SQLite columns (`soat_compania`, `soat_poliza`, `soat_vencimiento`) via `ALTER TABLE` guarded by a `PRAGMA table_info` check in `init_db()`, so existing rows simply get `NULL` for the new fields and re-running `init_db()` on an already-migrated DB is a no-op.
- Existing manifiestos without SOAT data extracted simply won't appear in SOAT alerts (no vencimiento = excluded, not treated as "expired").
- WhatsApp and OCR are both feature-additive and fail closed: if `WHATSAPP_*` env vars are unset, the scheduler simply skips sending; the webhook route still exists but any real Meta call would fail auth (expected until the user completes setup). If Tesseract isn't installed in a given environment, OCR fallback raises a clear error rather than crashing extraction of normal text PDFs (which don't need it).

## Open Questions

- None blocking. Whether to also verify `X-Hub-Signature-256` on the webhook is deferred, not blocking, per Risks above.
