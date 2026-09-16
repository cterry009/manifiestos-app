## Context

The backend is a single FastAPI process with SQLite storage and no concept of a user today — every route is open. The frontend is a client-side React SPA served as static files by the same backend, with no routing library (tab state only). Deployment target is a single container/instance (already an accepted constraint from the WhatsApp/SOAT change's APScheduler design), which makes server-side session storage in SQLite a reasonable, simple choice — no need for a distributed session store.

## Goals / Non-Goals

**Goals:**
- No one can read or modify manifiesto data without logging in.
- Logging in is simple: username + password, no external identity provider.
- The first admin account exists automatically after deploy, without a manual setup step beyond setting two env vars.
- Support more than one login (owner + accountant) without building a full user-management UI yet.
- WhatsApp intake and the SOAT scheduler keep working unauthenticated (they're not browser sessions and already have their own trust boundary).

**Non-Goals:**
- Role-based permissions — every authenticated user has full access, same as today's single-user reality.
- Self-service password reset, email verification, or "forgot password" flows.
- A user-management UI (add/remove/list users from the app itself) — a CLI script is enough for the expected 1-3 users.
- Login attempt rate-limiting/lockout — deferred, see Risks.
- Multi-tenancy (separate companies with isolated data) — still one shared dataset, just gated.

## Decisions

- **Session-based auth with an httponly cookie, not JWT.** For a single-instance deployment with server-side SQLite already in play, a `sesiones` table (token → user, expiry) is simpler than JWT: sessions can be revoked instantly (logout actually invalidates something), there's no signing-key management, and the frontend never touches the token directly (httponly cookie), which is a stronger default against XSS token theft than storing a JWT in localStorage.
- **Passwords hashed with bcrypt**, not a hand-rolled scheme. `bcrypt` is a small, well-audited, compiled dependency with prebuilt wheels (no Rust/C build toolchain needed at install time) — the standard choice for this kind of app.
- **Bootstrap via env vars, not a setup wizard.** On startup, if the `usuarios` table is empty and `ADMIN_USERNAME`/`ADMIN_PASSWORD` are set, that user is created. This matches how `MANIFIESTOS_DB_PATH` and the WhatsApp credentials are already configured (env vars at deploy time), and means a fresh cloud deploy has a working login with zero manual database steps.
- **Additional users via a CLI script (`create_user.py`), not a UI.** The realistic user count for this app is 1-3 people (owner, maybe an accountant or a second driver-admin). Building add/edit/remove-user screens is real scope for a need that a two-line `python create_user.py juan clave123` command already covers; a UI can be added later if the user count grows.
- **Fixed 30-day session TTL, not sliding.** Sliding expiration (extending on every request) would mean a write to `sesiones` on every authenticated call; for this app's usage pattern (checked once per session-open, not thousands of requests/sec) a flat 30-day expiry from login is simpler and good enough — a user who's inactive for a month logs in again, which is an acceptable trade-off for a small business tool.
- **`COOKIE_SECURE` env var, defaulting to `true`.** Cookies are `Secure` (HTTPS-only) by default, matching every real deployment target (Fly/Render/Railway all terminate TLS). It's set to `false` only for local `http://localhost` development, documented in README, so local dev isn't blocked by browsers refusing to store a `Secure` cookie over plain HTTP.
- **WhatsApp and scheduler routes are explicitly excluded from the auth dependency.** They're not called by a logged-in browser session — Meta calls the webhook directly, and the scheduler runs in-process. Their own trust mechanism (the webhook verify token, and the fact that the scheduler isn't HTTP-reachable at all) is unrelated to and unaffected by this change.
- **Frontend session check is a single `GET /api/auth/me` on load**, not decoding anything client-side (there's nothing to decode — the cookie is httponly and opaque to JS). A 401 from any API call during the session (e.g. expiry) triggers the same "show login" state via a lightweight custom DOM event, so the user isn't stuck looking at stale data with silently-failing requests.

## Risks / Trade-offs

- [Risk] No login rate-limiting means unlimited password guesses are possible → Mitigation: bcrypt's cost factor already makes each attempt slow (~100ms+), and this is a small business tool behind a non-guessable URL, not a public consumer app; documented as a follow-up if this ever becomes internet-facing at scale.
- [Risk] Losing the `ADMIN_USERNAME`/`ADMIN_PASSWORD` env values after the first successful boot means there's no "forgot password" self-service path → Mitigation: `create_user.py` can reset any user's password directly against the database (documented in README) as long as you have shell/exec access to the deployment.
- [Trade-off] Fixed (non-sliding) session TTL means an active user could theoretically get logged out mid-30-day-window edge case timing → acceptable; 30 days is generous for this usage pattern.
- [Risk] `usuarios`/`sesiones` are new tables with no foreign-key cascading enforced by SQLite unless `PRAGMA foreign_keys=ON` is set per-connection → Mitigation: session cleanup on logout is explicit (`DELETE FROM sesiones WHERE token = ?`), so orphaned rows aren't a functional problem even without cascade enforcement; a stray session row for a since-deleted user simply never validates (no matching join) — non-issue since there's no "delete user" path yet either.

## Migration Plan

- Additive SQLite tables (`usuarios`, `sesiones`) via `CREATE TABLE IF NOT EXISTS` in `init_db()`, same pattern as the rest of the schema — no impact on existing `manifiestos` data.
- **This change is breaking for anyone currently calling the API without a session** (the point of the change). Before deploying: set `ADMIN_USERNAME`/`ADMIN_PASSWORD` in the environment so the first login exists at boot; otherwise the app deploys with no way to log in.
- Rollback: revert the commit; existing `manifiestos` data is untouched since the new tables are additive and unrelated.

## Open Questions

- None blocking.
