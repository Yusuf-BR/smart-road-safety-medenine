# Test helpers

`backend/tests/conftest.py` provides three fixtures that every teammate should
reuse. They write real rows to the test database and sign real JWTs.

## `make_user(role, actif=True, password="motdepasse123")`

Creates a committed user and returns it. Emails are numbered automatically
(`user1@example.tn`, `user2@example.tn`…).

```python
def test_profile(make_user):
    user = make_user("responsable")
    assert user.role == "responsable"
```

## `auth_headers(role, actif=True)`

Creates a user and returns ready-to-use headers.

```python
def test_me(auth_headers):
    response = client.get("/auth/me", headers=auth_headers("citoyen"))
    assert response.status_code == 200
```

## `client_as(role)`

Returns a `TestClient` whose default headers carry the Bearer token.

```python
def test_admin_area(client_as):
    response = client_as("admin").get("/users")
    assert response.status_code == 200
```

`client_as("citoyen")` on `/users` gives 403, and a `TestClient` without headers
gives 401.

## Notes

- Tests always run on `TEST_DATABASE_URL` (default: the compose database on
  port 5433), never on the application database.
- The schema is created and the seed is applied once per session, then each
  test runs in one transaction that is rolled back at the end (D7). A test cannot
  leave rows behind for the next test.
- The API uses the same transaction: the `get_session` dependency is overridden
  in `conftest.py`. An endpoint write is rolled back with the test.
- The `seeded` fixture hands over the session with the full seed, including the
  three DEMO accounts (`admin@demo.tn`, `responsable@demo.tn`,
  `citoyen@demo.tn`).
- No test needs a clean database of its own: all tests see the seed and only the
  seed at the start.
- `pytest-randomly` shuffles the order of tests on every run and prints the seed
  used. Repeat a run with `pytest -p randomly --randomly-seed=<seed>`.
- `conftest.py` sets `BCRYPT_ROUNDS=4` before any app import (D6). Production
  hashes at 12. `test_bcrypt_default_cost.py` keeps both values in place.
- No `.env` is needed: fake secrets and passwords are set in `conftest.py`.

## Citizen-report helpers (Prompt 06)

`tests/report_helpers.py` provides `post_report(...)` (multipart creation),
`segment_midpoint(session, code)` (a point on a seeded segment), `offset_lat` /
`offset_lon`, and `fix_clock(monkeypatch, moment)` which freezes the service
clock for the daily limit and the seven-day duplicate window.

Photo tests build real images with Pillow: `make_jpeg()`, `make_png()` and
`jpeg_with_gps()` (a JPEG carrying a GPS EXIF block). The API re-encodes every
upload, so the tests read the stored file and assert the GPS block is gone and
the stored name is a random UUID, never the uploaded filename. `conftest.py`
points `UPLOAD_DIR` at a temporary directory, so the suite never writes into the
repository and no photo needs an external fixture.

## Interventions and dashboard helpers (Prompt 07)

`tests/intervention_helpers.py` prepares a computed, validated recommendation
(`prepare_validated_recommendations`), creates an intervention and advances it
through statuses (`advance`). `test_demo_activity.py` runs the manual demo seed
inside the test transaction and checks idempotency and DEMO labelling. The
dashboard tests compare every indicator to a direct SQL count, and
`test_dashboard_charts.py` checks the five official classes, seven categories and
four statuses with zero counts included.

## Remaining-gaps tests (profile, layers, attribute import, CSV)

- `test_profile.py` / `test_password_reset.py` create a user with `make_user`
  (known password) and sign a real token with `create_access_token` to exercise
  `PATCH /auth/me` and the admin reset.
- `test_report_intervention_layers.py` checks the two CA-09 segment layers
  (`signalements`, `interventions`): zero reports/interventions are
  `non_calcule`, a positive count gives class 1.
- `test_import_attributes.py` builds a CSV/GeoJSON attribute file and checks the
  upsert, the source metadata, per-row rejection with line numbers, and that
  stars and segment speeds are untouched.
- `test_segments_export.py` checks the CSV view and the shared
  `neutralise_cell` helper used by both exports.
