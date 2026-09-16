## Context

The app is a small FastAPI + SQLite backend and a React (Vite) PWA frontend, currently used by a single transport company with no authentication. `GET /api/manifiestos` returns the full unfiltered list; the frontend does all aggregation (monthly totals) client-side in `Dashboard.tsx`. Editing only exists as inline state in `UploadPanel.tsx`, tied to records just returned from `/upload`. There is no server-side filtering, no duplicate check, and no grouped reporting today.

## Goals / Non-Goals

**Goals:**
- Let a user correct any existing manifiesto from the Dashboard, not just right after upload.
- Let a user narrow the dashboard (table, stats, chart, Excel export) by date range, placa, and conductor.
- Warn on likely-duplicate uploads (same `manifiesto_no`) without blocking legitimate re-issues.
- Provide totals grouped by conductor and by placa for the current filter selection.

**Non-Goals:**
- Authentication / authorization / multi-user accounts (explicit follow-up TODO, out of scope here).
- Server-side pagination (current expected volume is low; client-side rendering of the full filtered list is acceptable).
- Historical audit trail of edits (who changed what, when) — out of scope for this change.

## Decisions

- **Filtering happens server-side via query params on the existing `GET /api/manifiestos` endpoint** (`desde`, `hasta`, `placa`, `conductor`) rather than a new endpoint, to keep one source of truth for "the list" and let the Excel export reuse the exact same filtered query. Alternative considered: filter client-side only — rejected because the Excel export must reflect the same filters, and duplicating filter logic in Python (export) and TypeScript (UI) invites drift.
- **`placa` and `conductor` filters use case-insensitive substring match** (`LIKE '%value%'` in SQLite), not exact match, since users will type partial plates/names. Date filters (`desde`/`hasta`) are inclusive, matched against `fecha_expedicion`.
- **Editing reuses the existing `PUT /api/manifiestos/{id}` endpoint** — no backend change needed for editing itself, only a frontend UI addition (an edit mode on each Dashboard row, reusing the field list/inputs already built for `UploadPanel.tsx`'s post-upload editor). Extracting a shared `ManifiestoFieldsEditor` component avoids duplicating the field list twice.
- **Duplicate detection is a warning, not a hard block.** `POST /api/manifiestos/upload` will check for an existing row with the same `manifiesto_no` after extraction; if found, the response includes a `posible_duplicado` flag with the existing record's id/date, and the frontend shows a confirm/discard prompt instead of silently saving. The record is only persisted after the user confirms (or immediately if no duplicate is detected). This avoids false positives blocking legitimate re-issued manifest numbers while still catching accidental double-uploads.
- **Driver/plate report is a new `GET /api/manifiestos/report` endpoint** that accepts the same filter params (`desde`, `hasta`, `placa`, `conductor`) and returns two grouped aggregates (`por_conductor`, `por_placa`) computed in SQL (`GROUP BY`), rather than reusing the flat list endpoint and aggregating in the frontend — keeps the aggregation logic in one place and scales better if the dataset grows.
- **No new frontend routing library.** The report view is added as a third tab in the existing `App.tsx` tab-bar state machine (`upload` | `dashboard` | `reporte`), consistent with the current lightweight approach (no react-router).

## Risks / Trade-offs

- [Risk] SQLite `LIKE` filtering is case-insensitive only for ASCII by default → Colombian names/plates are ASCII, so acceptable; not solved for non-ASCII input.
- [Risk] Duplicate check only compares `manifiesto_no` as a string; two different companies could coincidentally reuse the same number → Mitigation: warning is shown with enough context (fecha, empresa, valor) for the user to judge, not a silent auto-merge or auto-reject.
- [Risk] Adding query params to `GET /api/manifiestos` changes its contract → Mitigation: all new params are optional with `None` defaults; existing no-filter calls behave exactly as before (non-breaking, per proposal.md).
- [Trade-off] Editing UI logic duplicated between "just uploaded" (UploadPanel) and "editing from dashboard" flows is avoided by extracting a shared field-editor component, at the cost of a small refactor of `UploadPanel.tsx`.

## Migration Plan

- Purely additive backend changes (new optional query params, new endpoint) — no DB schema migration needed, no data backfill.
- Deploy backend and frontend together as usual (single Docker image); no ordering constraint since new params are optional and old frontend builds would simply ignore them.
- Rollback: revert the commit; no persisted data shape changes to undo.

## Open Questions

- None blocking — proceed with the decisions above.
