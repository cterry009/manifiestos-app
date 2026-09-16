## Why

The dashboard currently only supports viewing and deleting manifests. Once a user leaves the upload screen, a wrong field can no longer be corrected without re-uploading the PDF. As the number of manifests grows past a handful, the flat table becomes hard to scan without filters, and nothing stops the same manifest PDF from being uploaded twice. There is also no way to see performance broken down by driver or plate, which is the first thing a transport company with more than one vehicle will ask for. These four gaps are the most requested, lowest-risk improvements identified after the initial version shipped, and none of them require authentication to be useful — user accounts/login are explicitly out of scope for this change and remain a follow-up TODO.

## What Changes

- Add an edit action on each row of the Dashboard table that opens the same field-editing form already used right after upload, backed by the existing `PUT /api/manifiestos/{id}` endpoint.
- Add filter controls above the Dashboard table/chart: date range (from/to), plate, and driver (free-text, case-insensitive contains match). Filters apply to the table, the stat cards, the monthly chart, and the Excel export.
- Detect duplicate `manifiesto_no` values on upload: if a manifest with the same number already exists, warn the user before saving and let them choose to save anyway (e.g. legitimate re-issue) or discard.
- Add a "Por conductor / placa" report view: totals (viajes, valor total, anticipo) grouped by conductor and by placa, for the currently applied filters.

## Capabilities

### New Capabilities
- `manifiesto-editing`: editing an existing manifiesto record from the dashboard (not just right after upload)
- `dashboard-filtering`: filtering the dashboard view (table, stats, chart, export) by date range, plate, and driver
- `duplicate-detection`: detecting and warning about duplicate manifiesto numbers at upload time
- `driver-vehicle-report`: aggregated totals grouped by conductor and by placa

### Modified Capabilities
(none — this is the first tracked change for this project; no existing `openspec/specs/` yet)

## Impact

- Backend (`backend/main.py`, `backend/db.py`): new query params on `GET /api/manifiestos` for filtering, a duplicate-check response on upload, and a new `GET /api/manifiestos/report` endpoint for driver/plate aggregation. Excel export must respect the same filters.
- Frontend (`frontend/src/components/Dashboard.tsx`, `frontend/src/api.ts`, `frontend/src/types.ts`): filter bar UI, inline edit UI reusing existing field-editing patterns from `UploadPanel.tsx`, new report view/tab, duplicate-warning UI on upload in `UploadPanel.tsx`.
- No breaking changes to existing endpoints; new params are additive and optional.
- Authentication/login is explicitly NOT part of this change and is left as a TODO for a future change.
