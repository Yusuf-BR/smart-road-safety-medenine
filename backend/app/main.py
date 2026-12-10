"""FastAPI application entry point.

Run locally: uvicorn app.main:app --reload
Swagger UI: http://localhost:8000/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health_router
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

# Vite dev server and docker-compose web service.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
