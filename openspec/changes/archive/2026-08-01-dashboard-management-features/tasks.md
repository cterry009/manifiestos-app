## 1. Backend: filtering

- [x] 1.1 Add `desde`, `hasta`, `placa`, `conductor` optional query params to `GET /api/manifiestos`
- [x] 1.2 Add a `list_manifiestos(filters)` variant in `db.py` building a parameterized `WHERE` clause (date range inclusive, `LIKE '%value%' COLLATE NOCASE` for placa/conductor)
- [x] 1.3 Update `export_excel` endpoint to accept the same filter params and pass the filtered records into `build_excel`

## 2. Backend: duplicate detection

- [x] 2.1 Add `find_by_manifiesto_no(manifiesto_no)` in `db.py`
- [x] 2.2 In `POST /api/manifiestos/upload`, after extraction, check for an existing record with the same `manifiesto_no`
- [x] 2.3 Add a `?force=true` query param: if a duplicate exists and `force` is not set, return HTTP 409 with the existing record's `id`, `fecha_expedicion`, `empresa`; if `force=true`, save normally
- [x] 2.4 Verify a normal (non-duplicate) upload still returns 200 and saves immediately, unchanged

## 3. Backend: driver/vehicle report

- [x] 3.1 Add `report_by_conductor_y_placa(filters)` in `db.py` using SQL `GROUP BY conductor` and `GROUP BY placa` (COALESCE null/empty to a "Sin dato" label), summing `valor_total`, `valor_anticipo`, counting rows
- [x] 3.2 Add `GET /api/manifiestos/report` endpoint accepting the same filter params as the list endpoint, returning `{ por_conductor: [...], por_placa: [...] }`

## 4. Frontend: shared editor + Dashboard editing

- [x] 4.1 Extract a shared `ManifiestoFieldsEditor` component (field list + inputs) out of `UploadPanel.tsx`, parameterized by value/onChange
- [x] 4.2 Use `ManifiestoFieldsEditor` in `UploadPanel.tsx`'s existing post-upload flow (no behavior change)
- [x] 4.3 Add an edit action per row in `Dashboard.tsx`'s table, toggling an inline edit form using `ManifiestoFieldsEditor`
- [x] 4.4 Wire save (`PUT /api/manifiestos/{id}` via `updateManifiesto`) and cancel (revert, no request) for the row editor

## 5. Frontend: filters

- [x] 5.1 Add filter state (desde, hasta, placa, conductor) and a filter bar UI to `Dashboard.tsx`
- [x] 5.2 Update `listManifiestos` in `api.ts` to accept and serialize filter params as query string
- [x] 5.3 Refetch manifiestos when filters change (debounced for text inputs) and recompute stat cards/monthly chart from the filtered result
- [x] 5.4 Pass active filters into the Excel export link (`excelExportUrl`) so the download matches the current filter state
- [x] 5.5 Add a "Limpiar filtros" control that resets to the unfiltered view

## 6. Frontend: duplicate warning UI

- [x] 6.1 Handle HTTP 409 from `uploadManifiesto` in `UploadPanel.tsx` as a distinct case (not a generic error)
- [x] 6.2 Show a confirm/discard prompt with the existing record's date and empresa when a 409 is received
- [x] 6.3 On confirm, retry the upload with `force=true`; on discard, drop the pending file with no further action

## 7. Frontend: driver/vehicle report view

- [x] 7.1 Add a third tab ("Reporte") to `App.tsx`'s tab-bar alongside Subir/Dashboard
- [x] 7.2 Add `getReport(filters)` to `api.ts` calling `GET /api/manifiestos/report`
- [x] 7.3 Build a `Reporte.tsx` component rendering two tables (por conductor, por placa) with viajes/valor total/anticipo columns, reusing the Dashboard's active filters

## 8. Verification

- [x] 8.1 Type-check frontend (`npx tsc --noEmit`)
- [x] 8.2 Manually re-upload the sample manifiesto (84614) and confirm normal upload still works unchanged
- [x] 8.3 Upload the same PDF a second time and confirm the duplicate warning appears, then confirm both "guardar de todas formas" and "descartar" paths work
- [x] 8.4 Verify filters narrow the table/stats/chart/export consistently in the browser preview
- [x] 8.5 Verify the report view totals match manual sums for the seeded data
- [x] 8.6 Confirm no login/auth code was added (out of scope per proposal.md)
