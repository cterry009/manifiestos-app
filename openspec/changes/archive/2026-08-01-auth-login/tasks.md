## 1. Backend: storage and password hashing

- [x] 1.1 Add `bcrypt` to `backend/requirements.txt`
- [x] 1.2 Add `usuarios` and `sesiones` tables to `db.py`'s `SCHEMA`
- [x] 1.3 Add `get_user_by_username`, `create_user`, `count_users`, `create_session`, `get_user_by_session`, `delete_session` to `db.py`

## 2. Backend: auth module

- [x] 2.1 Create `backend/auth.py` with `hash_password`/`verify_password` (bcrypt), `bootstrap_admin()`, `login()`, `set_session_cookie()`, `clear_session_cookie()`, and the `get_current_user` FastAPI dependency
- [x] 2.2 Call `auth.bootstrap_admin()` in `main.py` on startup, after `db.init_db()`

## 3. Backend: routes

- [x] 3.1 Add `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` to `main.py`
- [x] 3.2 Add `Depends(auth.get_current_user)` to every `/api/manifiestos*` route (upload, list, report, alertas/soat, edit, delete, export/excel)
- [x] 3.3 Confirm `/api/whatsapp/webhook` (GET+POST) and the scheduler are untouched (no auth dependency added)

## 4. Backend: user management CLI

- [x] 4.1 Create `backend/create_user.py`: `python create_user.py <username> <password>` upserts a user (creates if new, resets password if it exists)

## 5. Frontend: login UI

- [x] 5.1 Add `login()`, `logout()`, `me()` to `api.ts`; add `credentials: 'include'` to every fetch call
- [x] 5.2 In `handle()` in `api.ts`, dispatch a custom `auth:unauthorized` window event on a 401 response before throwing
- [x] 5.3 Create `Login.tsx`: username/password form, calls `api.login()`, shows an inline error on failure
- [x] 5.4 In `App.tsx`, check `api.me()` on load; show `Login` when unauthenticated, the existing tab app when authenticated; listen for `auth:unauthorized` to drop back to the login screen
- [x] 5.5 Add a logout button to the app header, calling `api.logout()` and returning to the login screen

## 6. Documentation

- [x] 6.1 Document `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `COOKIE_SECURE` env vars and the `create_user.py` script in `README.md`, including the local-dev `COOKIE_SECURE=false` note

## 7. Verification

- [x] 7.1 Type-check frontend (`npx tsc --noEmit`)
- [x] 7.2 Confirm a fresh DB with `ADMIN_USERNAME`/`ADMIN_PASSWORD` set boots with a working login
- [x] 7.3 Confirm every `/api/manifiestos*` route returns 401 without a session and works normally with one, via curl
- [x] 7.4 Confirm the WhatsApp webhook tests from the previous change still pass unauthenticated (no regression)
- [x] 7.5 Confirm the browser flow end to end: login screen on load, successful login shows the app, logout returns to the login screen
- [x] 7.6 Confirm `create_user.py` can add a second user who can also log in
