"""FastAPI application entry point.

Run locally: uvicorn app.main:app --reload
Swagger UI: http://localhost:8000/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    auth_router,
    dashboard_router,
    health_router,
    import_router,
    interventions_router,
    parameters_router,
    recommendations_router,
    reports_router,
    risk_router,
    segments_router,
    users_router,
)
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Plateforme d'aide à la décision pour la sécurité routière dans le gouvernorat de "
        "Médenine. Elle couvre uniquement le volet infrastructure du Système Sûr (CR-10). "
        "Les Star Ratings proviennent exclusivement des imports iRAP/VIDA (CR-02)."
    ),
)

# Allowed origins come from CORS_ORIGINS (comma-separated). Never a wildcard.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(risk_router)
app.include_router(recommendations_router)
app.include_router(parameters_router)
app.include_router(segments_router)
app.include_router(import_router)
app.include_router(reports_router)
app.include_router(interventions_router)
app.include_router(dashboard_router)
