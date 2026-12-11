"""Authentication endpoints: register, login, current user.

Register and login are the only public routes (UT-01). `/auth/me` accepts every
authenticated role.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_session
from app.core.security import create_access_token, require_role
from app.models import Utilisateur
from app.schemas.auth import LoginIn, ProfileUpdateIn, RegisterIn, TokenResponse, UserPublic
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["authentification"])

ALL_ROLES = ("admin", "responsable", "citoyen")


@router.post(
    "/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un compte citoyen",
)
def register(payload: RegisterIn, session: Session = Depends(get_session)) -> Utilisateur:
    """Public registration. The account is always a `citoyen`."""
    try:
        return auth_service.register_citoyen(session, payload.nom, payload.email, payload.password)
    except auth_service.EmailAlreadyUsed as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    except auth_service.InvalidInput as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error)) from error


@router.post("/login", response_model=TokenResponse, summary="Se connecter")
def login(payload: LoginIn, session: Session = Depends(get_session)) -> TokenResponse:
    """Return a Bearer token. Unknown email and wrong password give the same error."""
    try:
        user = auth_service.authenticate(session, payload.email, payload.password)
    except auth_service.InvalidCredentials:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Identifiants invalides.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    token = create_access_token(user.id, user.role)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.get("/me", response_model=UserPublic, summary="Compte courant")
def me(current_user: Utilisateur = Depends(require_role(*ALL_ROLES))) -> Utilisateur:
    """Return the authenticated user."""
    return current_user


@router.patch("/me", response_model=UserPublic, summary="Mettre à jour son profil")
def update_me(
    payload: ProfileUpdateIn,
    session: Session = Depends(get_session),
    current_user: Utilisateur = Depends(require_role(*ALL_ROLES)),
) -> Utilisateur:
    """Change the name and/or password of the authenticated user (UT-06).

    A password change needs the current password. Role and e-mail are not
    editable here.
    """
    try:
        return auth_service.update_profile(
            session,
            current_user,
            nom=payload.nom,
            current_password=payload.current_password,
            new_password=payload.new_password,
        )
    except auth_service.InvalidInput as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error)) from error
