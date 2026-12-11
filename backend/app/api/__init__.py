"""API routers. Routers only validate, call a service and return."""

from app.api.auth import router as auth_router
from app.api.dashboard import router as dashboard_router
from app.api.health import router as health_router
from app.api.import_data import router as import_router
from app.api.interventions import router as interventions_router
from app.api.parameters import router as parameters_router
from app.api.recommendations import router as recommendations_router
from app.api.reports import router as reports_router
from app.api.risk import router as risk_router
from app.api.segments import router as segments_router
from app.api.users import router as users_router

__all__ = [
    "auth_router",
    "dashboard_router",
    "health_router",
    "import_router",
    "interventions_router",
    "parameters_router",
    "recommendations_router",
    "reports_router",
    "risk_router",
    "segments_router",
    "users_router",
]
