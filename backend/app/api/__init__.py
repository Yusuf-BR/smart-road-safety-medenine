"""API routers. Routers only validate, call a service and return."""

from app.api.health import router as health_router

__all__ = ["health_router"]
