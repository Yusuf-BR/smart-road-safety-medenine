# PROMPT 02 — V85 fix + Authentication and RBAC (paste into Freebuff)

Read AGENTS.md and docs/spec/data-model.md first. Branch: `feature/auth`.
Modules: UT-01 to UT-05, UT-08 (journal). Rules touched: CR-05, CR-09, CR-11.

## Part 0 — Fix the V85 mapping in the seed (bug from Prompt 01)

The V85 values were mapped to the wrong routes. The correct mapping from Table 2 of the report (point → V85 in km/h):

| Measurement point | Route in our data | V85 |
|---|---|---|
| RL941 Aghir – Houmt Souk | RL941 | 81 |
| RR117 El May | RR117 El May | 90 |
| RR117 côté Zarzis | RR117 côté Zarzis | 96 |
| RN19 | RN19 | 96 |
| RR108 point 1 | RR108, first half of its segments | 92 |
| RR108 point 2 | RR108, second half of its segments | 84 |
| RR118 Oued Bouhamed | RR118 | **100** |
| RN1 Hassi Amor | RN1 Médenine–Hassi Amor | **75** |
| (no measurement in the report) | RN1 Gabès–Médenine | 75, flagged as an assumption |

- Speed limits stay as they are (demo values). V85 and limit are separate columns.
- Log decision D4 in `docs/decisions.md`: "RN1 Gabès–Médenine has no V85 measurement; Hassi Amor value reused."
- Add `backend/tests/test_v85_mapping.py` asserting exactly the table above (per route and per RR108 half).
- Re-run the seed: it must stay idempotent. If values are already stored, update them; do not duplicate rows.

## Part 1 — Security utilities (`app/core/security.py`)

- Password hashing with `argon2-cffi` or `bcrypt` directly. Do NOT use passlib.
- JWT (HS256) with `python-jose` or `PyJWT`. Secret, algorithm and expiry (default 60 min) come from environment variables via the existing settings. Add them to `.env.example`. The secret has no hard-coded default in production code (a clearly fake dev value in `.env.example` only).
- Token payload: `sub` (user id), `role`, `exp`.
- `get_current_user` dependency: reads the Bearer token, loads the user, rejects invalid, expired, or inactive accounts.
- `require_role(*roles)` dependency factory. It must **mark the returned dependency** (for example an attribute `_required_roles`) so a test can discover it. This is the only way routes are protected (UT-04, CR-11).
- Password rule: at least 8 characters. Email stored lowercased, unique.

## Part 2 — Endpoints (`app/api/auth.py`, `app/api/users.py`)

| Endpoint | Role | Behaviour |
|---|---|---|
| `POST /auth/register` | public | Creates a **citoyen only**. A `role` field in the body is ignored or rejected. Returns the user without any password data. |
| `POST /auth/login` | public | Returns `access_token`, `token_type`, `expires_in`. Same generic error for unknown email and wrong password (no user enumeration). Inactive user cannot log in. |
| `GET /auth/me` | any authenticated | Returns the current user. |
| `GET /users` | admin | Paginated list (`limit`, `offset`), optional filters `role`, `actif`. |
| `POST /users` | admin | Create an account with any role. |
| `PATCH /users/{id}` | admin | Change `role` and/or `actif`. An admin cannot demote or deactivate themselves (409). |

Rules:
- Pydantic schemas never expose the password hash.
- Every role or active-status change and every login success/failure writes a row to `historique` (entite `auth` or `utilisateur`, who, when, old and new value). This is the journal required by UT-08. Never log passwords or tokens.
- CORS: allowed origins from an environment variable (default the Vite dev URL). No wildcard.
- Seed three DEMO accounts: `admin@demo.tn`, `responsable@demo.tn`, `citoyen@demo.tn`, with passwords read from environment variables (documented in README, labelled DEMO). Seed stays idempotent.

## Part 3 — Test helpers (important: teammates will reuse them)

In `backend/tests/conftest.py` add fixtures:
- `make_user(role, actif=True)` returning a user.
- `auth_headers(role)` returning ready-to-use `{"Authorization": "Bearer ..."}` for `admin`, `responsable`, `citoyen`.
- `client_as(role)` returning an httpx client already authenticated.
Document them in a short `docs/testing.md` with two examples.

## Part 4 — Frontend plumbing only (no pages)

- `src/api/client.ts`: attach the Bearer token, handle 401 by clearing the session.
- `src/auth/AuthContext.tsx`: `user`, `login(email, password)`, `logout()`, `hasRole(...)`.
- `src/auth/ProtectedRoute.tsx`: redirects to `/login` if not authenticated, or shows "accès refusé" if the role is not allowed.
- Add an empty `/login` route placeholder. The real Login and Register pages are for a teammate later.

## Required tests (one file each)

- `test_security_utils.py`: hash and verify; JWT created and decoded; an expired token is rejected (use a controllable clock or a negative expiry); a tampered token is rejected.
- `test_auth_register.py`: success; duplicate email (case-insensitive); weak password; `role` in body cannot create an admin; response has no hash.
- `test_auth_login.py`: success; wrong password and unknown email return the same error; inactive user rejected; token has the right claims.
- `test_rbac.py`: parametrized matrix of role × endpoint with expected 200/403 (citoyen blocked from `/users`, admin allowed, no token gives 401).
- `test_users_admin.py`: create, list with filters, role change, deactivate; admin cannot demote or deactivate self; each change creates a `historique` row.
- `test_route_protection.py` (**CR-11 / UT-04 guard**): iterate `app.routes` and assert every route has `require_role` or is in an explicit whitelist (`/health`, `/docs`, `/redoc`, `/openapi.json`, `/auth/register`, `/auth/login`). Adding an unprotected route later must make this test fail. Include a short comment explaining why.
- `test_auth_journal.py`: login success and failure create journal rows; no password or token appears in any stored value.

## Acceptance criteria

- Swagger at `/docs` has an Authorize button and the new endpoints.
- The three demo accounts log in and see the right permissions.
- `pytest` fully green, coverage printed, backend coverage stays at or above 90 %.
- `docs/decisions.md` has D4. `docs/conformity.md` updated for CR-05 (speed data) and CR-11 (route protection test).
- `npm run build` still passes.

## Must not do

No segments, report or score endpoints yet. No real Login or Register pages. No role escalation through register. No tokens or passwords in logs. Do not use passlib.

End with: files changed, test output, CR rules touched, open questions.
