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
