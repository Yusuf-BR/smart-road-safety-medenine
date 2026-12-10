# PROMPT 03 — Housekeeping (paste into Freebuff)

Read AGENTS.md first. Branch: `chore/housekeeping` (from an up-to-date `main`). Small task, no new features.

## Goals

1. **bcrypt cost configurable.**
   - Add `BCRYPT_ROUNDS` to settings (default 12, from environment).
   - The test environment sets it to 4 (in `conftest.py` or `pytest.ini`).
   - Add `backend/tests/test_bcrypt_default_cost.py` asserting the production default is at least 12 and that the test setting is lower.
   - Report the full-suite duration before and after.
2. **CI works on a clean checkout.** Update `.github/workflows/ci.yml` so it provides every variable the settings require: `JWT_SECRET` (fake value), `DEMO_ADMIN_PASSWORD`, `DEMO_RESPONSABLE_PASSWORD`, `DEMO_CITOYEN_PASSWORD` (fake values, use the exact names found in `config.py`), `BCRYPT_ROUNDS=4`, and the database URLs. You cannot run GitHub here: say clearly that this is untested on GitHub and give the local command that simulates it (a fresh `.env`-less run with only those variables exported).
3. **README first steps.** Add: copy `.env.example` to `.env`, list every required variable with a one-line meaning, how to start (`docker compose up --build`), how to seed, how to run tests (inside the container and from a local venv), and how to reset the database (`docker compose down -v`).
4. **Decisions.** Append D6 to `docs/decisions.md`: "bcrypt cost is 12 in production and 4 in tests, to keep the suite fast."

## Acceptance criteria

- Full suite green and clearly faster (report both durations).
- No behavior change to the API.
- README lets a new teammate run the project from zero.

## Must not do

No new endpoints, no schema changes, no weakening of the production hashing cost.

End with: files changed, test output with duration, open questions.
