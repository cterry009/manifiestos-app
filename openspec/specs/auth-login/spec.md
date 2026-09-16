# auth-login Specification

## Purpose
TBD - created by archiving change auth-login. Update Purpose after archive.
## Requirements
### Requirement: Login with username and password
The system SHALL let a user authenticate with a username and password, establishing a session on success.

#### Scenario: Successful login
- **WHEN** a user submits a username and password matching an existing account
- **THEN** the system creates a session, sets an httponly session cookie, and the user is treated as authenticated for subsequent requests

#### Scenario: Wrong credentials
- **WHEN** a user submits a username that doesn't exist, or a password that doesn't match
- **THEN** the system responds with HTTP 401 and does not create a session or set a cookie, without revealing whether the username or the password was wrong

### Requirement: Logout
The system SHALL let an authenticated user end their session.

#### Scenario: Logout invalidates the session
- **WHEN** an authenticated user logs out
- **THEN** the session is deleted server-side and the session cookie is cleared, so replaying the old cookie no longer authenticates

### Requirement: First admin bootstrap
The system SHALL automatically create the first user account from configured environment variables when no accounts exist yet, so a fresh deployment has a working login without manual database setup.

#### Scenario: Fresh deployment with admin env vars set
- **WHEN** the backend starts, no users exist yet, and `ADMIN_USERNAME`/`ADMIN_PASSWORD` are set
- **THEN** a user with that username and a hashed version of that password is created

#### Scenario: Users already exist
- **WHEN** the backend starts and at least one user already exists
- **THEN** no bootstrap user is created, even if `ADMIN_USERNAME`/`ADMIN_PASSWORD` are set

#### Scenario: No admin env vars and no users
- **WHEN** the backend starts with no users and no `ADMIN_USERNAME`/`ADMIN_PASSWORD` configured
- **THEN** the app still starts (does not crash), but no one can log in until a user is created via the CLI script

### Requirement: Manifiesto API requires authentication
The system SHALL require a valid authenticated session for every manifiesto-related API route (list, upload, edit, delete, report, SOAT alerts, Excel export).

#### Scenario: Authenticated request succeeds
- **WHEN** a request to a manifiesto API route includes a valid session cookie
- **THEN** the request is processed normally, identical to today's behavior

#### Scenario: Unauthenticated request is rejected
- **WHEN** a request to a manifiesto API route has no session cookie, or an invalid/expired one
- **THEN** the system responds with HTTP 401 and does not perform the requested action or return any manifiesto data

### Requirement: WhatsApp and scheduler routes remain unauthenticated
The system SHALL NOT require a browser session for the WhatsApp webhook or the SOAT alert scheduler, since they are not browser-facing and already have their own trust mechanism.

#### Scenario: WhatsApp webhook unaffected
- **WHEN** Meta calls the WhatsApp webhook (verification or incoming message)
- **THEN** the request is processed exactly as before this change, without needing a session cookie

### Requirement: Frontend shows a login screen when not authenticated
The system SHALL present a login form instead of the app when there is no valid session, and return to it if the session becomes invalid while in use.

#### Scenario: Not logged in on load
- **WHEN** the app loads and there is no valid session
- **THEN** the user sees a login form instead of the Subir/Dashboard/Reporte tabs

#### Scenario: Session expires mid-use
- **WHEN** a logged-in user's session becomes invalid (expired or deleted) and they trigger an API call
- **THEN** the app detects the 401 and shows the login screen again, instead of silently failing or showing stale/broken data

#### Scenario: Successful login shows the app
- **WHEN** a user submits correct credentials on the login form
- **THEN** the app immediately shows the normal Subir/Dashboard/Reporte experience without a page reload

