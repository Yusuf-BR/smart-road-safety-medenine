"""API routers. Routers only validate, call a service and return."""

from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.users import router as users_router

__all__ = ["auth_router", "health_router", "users_router"]
