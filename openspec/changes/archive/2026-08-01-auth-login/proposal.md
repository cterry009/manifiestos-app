## Why

Since the first version, the app has had no authentication: anyone with the deployed URL can view, edit, or delete every manifiesto, download the full Excel export, and see financial data (valores, anticipos, saldos). This was explicitly flagged as a blocker before going to production and deferred as a TODO across the last two changes. Now that the app is feature-complete enough to actually deploy, this is the remaining gate.

## What Changes

- Add username/password login, gating the web app and its API behind an authenticated session (httponly cookie).
- Add a bootstrap mechanism: the first admin user is created automatically on startup from `ADMIN_USERNAME`/`ADMIN_PASSWORD` env vars if no users exist yet; additional users (e.g. an accountant) are added via a small CLI script, not a full user-management UI (out of scope for this change).
- **BREAKING**: every `/api/manifiestos*` route now requires an authenticated session; a client calling these endpoints without logging in first receives HTTP 401 instead of data.
- The WhatsApp webhook (`/api/whatsapp/webhook`) and the SOAT daily scheduler are explicitly NOT gated by this login — they already have their own trust mechanism (Meta's verify token) and are not browser-facing.

## Capabilities

### New Capabilities
- `auth-login`: username/password login, session cookie, logout, and protecting the manifiesto API behind an authenticated session

### Modified Capabilities
(none — existing capabilities like `manifiesto-editing` or `dashboard-filtering` don't change their behavior for an authenticated user, they simply now require being logged in first; that's a cross-cutting access-control change captured entirely in the new `auth-login` capability, not a change to what those features do)

## Impact

- Backend (`backend/db.py`): new `usuarios` and `sesiones` tables (additive migration, same pattern as the SOAT columns migration).
- Backend (`backend/auth.py`, new): password hashing (bcrypt), session creation/validation, the `get_current_user` FastAPI dependency, and admin bootstrap.
- Backend (`backend/main.py`): new `/api/auth/login`, `/api/auth/logout`, `/api/auth/me` routes; every existing `/api/manifiestos*` route gets `Depends(auth.get_current_user)`. WhatsApp and static-file routes are untouched.
- Backend (`backend/create_user.py`, new): a one-off CLI script (`python create_user.py <usuario> <password>`) to add or reset additional users.
- Frontend (`frontend/src/`): a `Login` screen; `App.tsx` checks session on load and shows the login screen instead of the app when not authenticated; a logout action in the header; `api.ts` sends cookies with every request and surfaces 401s so the app can drop back to the login screen mid-session (e.g. after the session expires).
- Deployment: `ADMIN_USERNAME` and `ADMIN_PASSWORD` become required env vars for a fresh deployment to have a working login on first boot.
- Out of scope: password reset/forgot-password flow, role-based permissions (every logged-in user can do everything), a user-management UI, and login rate-limiting/lockout (noted as a follow-up in design.md).
