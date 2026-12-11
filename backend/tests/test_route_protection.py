"""Every API route declares its minimum role (UT-04, CR-11 guard).

This is an architecture test: it walks the real FastAPI route table. When a new
route is added without `require_role(...)`, this test fails. That is the point:
no unprotected route can reach production silently. Only the listed public
routes (health, documentation, register, login) are allowed to be open.
"""

from app.main import app
from fastapi.routing import APIRoute

# Paths that are public by design.
WHITELIST = {
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/docs/oauth2-redirect",
    "/auth/register",
    "/auth/login",
}


def _iter_api_routes(routes):
    """Yield APIRoutes, including those inside `include_router` wrappers."""
    for route in routes:
        if isinstance(route, APIRoute):
            yield route
        inner = getattr(route, "routes", None) or getattr(
            getattr(route, "original_router", None), "routes", None
        )
        if inner:
            yield from _iter_api_routes(inner)


def _required_roles(route: APIRoute) -> list[tuple[str, ...]]:
    """Collect `_required_roles` markers from the route dependency tree."""
    found: list[tuple[str, ...]] = []
    stack = [route.dependant]
    while stack:
        dependant = stack.pop()
        marker = getattr(dependant.call, "_required_roles", None)
        if marker:
            found.append(tuple(marker))
        stack.extend(dependant.dependencies)
    return found


def test_every_non_public_route_requires_a_role():
    unprotected = []
    for route in _iter_api_routes(app.routes):
        if route.path in WHITELIST:
            continue
        if not _required_roles(route):
            unprotected.append(f"{sorted(route.methods or set())} {route.path}")
    assert not unprotected, f"routes without require_role: {unprotected}"


def test_public_routes_stay_public():
    """The whitelist must match real routes, so a typo cannot hide a route."""
    paths = {route.path for route in _iter_api_routes(app.routes)}
    assert {"/health", "/auth/register", "/auth/login"} <= paths


def test_require_role_only_names_known_roles():
    """A typo in a role name would silently lock a route: refuse it here."""
    valid = {"admin", "responsable", "citoyen"}
    for route in _iter_api_routes(app.routes):
        for roles in _required_roles(route):
            assert set(roles) <= valid, (route.path, roles)


def test_risk_and_recommendation_routes_are_protected():
    """The new module 4 routes must carry their documented roles."""
    expected = {
        "/risk/recompute": {"admin", "responsable"},
        "/risk/segments": {"admin", "responsable"},
        "/risk/segments/{segment_id}": {"admin", "responsable"},
        "/recommendations": {"admin", "responsable"},
        "/recommendations/generate": {"responsable"},
        "/recommendations/{recommendation_id}": {"responsable"},
        "/parameters": {"admin"},
        "/parameters/{cle}": {"admin"},
    }
    found = {}
    for route in _iter_api_routes(app.routes):
        if route.path in expected:
            found.setdefault(route.path, set()).update(
                role for roles in _required_roles(route) for role in roles
            )
    for path, roles in expected.items():
        assert found.get(path) == roles, (path, found.get(path))


def test_require_role_marks_the_dependency():
    from app.core.security import require_role

    dependency = require_role("admin", "responsable")
    assert dependency._required_roles == ("admin", "responsable")
