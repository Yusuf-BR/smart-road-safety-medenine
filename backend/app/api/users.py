"""User administration endpoints. Every route requires the `admin` role."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.core.security import require_role
from app.models import Utilisateur
from app.schemas.auth import PasswordResetIn, UserCreateIn, UserPage, UserPublic, UserUpdateIn
from app.services import auth as auth_service

router = APIRouter(prefix="/users", tags=["utilisateurs"])

admin_only = require_role("admin")


@router.get("", response_model=UserPage, summary="Lister les utilisateurs")
def list_users(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    role: str | None = Query(None, pattern="^(admin|responsable|citoyen)$"),
    actif: bool | None = None,
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(admin_only),
) -> UserPage:
    """Paginated list with optional `role` and `actif` filters."""
    conditions = []
    if role is not None:
        conditions.append(Utilisateur.role == role)
    if actif is not None:
        conditions.append(Utilisateur.actif.is_(actif))

    total = session.scalar(
        select(func.count()).select_from(Utilisateur).where(*conditions)
    ) or 0
    rows = session.scalars(
        select(Utilisateur)
        .where(*conditions)
        .order_by(Utilisateur.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return UserPage(
        items=[UserPublic.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un utilisateur",
)
def create_user(
    payload: UserCreateIn,
    session: Session = Depends(get_session),
    admin: Utilisateur = Depends(admin_only),
) -> Utilisateur:
    """Create an account with any role."""
    try:
        return auth_service.create_user(
            session,
            nom=payload.nom,
            email=payload.email,
            password=payload.password,
            role=payload.role,
            acteur_id=admin.id,
        )
    except auth_service.EmailAlreadyUsed as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    except auth_service.InvalidInput as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error)) from error


@router.patch("/{user_id}", response_model=UserPublic, summary="Modifier un utilisateur")
def update_user(
    user_id: int,
    payload: UserUpdateIn,
    session: Session = Depends(get_session),
    admin: Utilisateur = Depends(admin_only),
) -> Utilisateur:
    """Change `role` and/or `actif`. Self demotion and self deactivation give 409."""
    try:
        return auth_service.update_user(
            session, user_id, admin.id, role=payload.role, actif=payload.actif
        )
    except auth_service.UserNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except auth_service.SelfModification as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error


@router.post(
    "/{user_id}/reset-password",
    response_model=UserPublic,
    summary="Réinitialiser le mot de passe d'un utilisateur",
)
def reset_password(
    user_id: int,
    payload: PasswordResetIn,
    session: Session = Depends(get_session),
    admin: Utilisateur = Depends(admin_only),
) -> Utilisateur:
    """Admin-assisted password reset (UT-07). The password is never journaled."""
    try:
        return auth_service.reset_password(
            session, user_id, payload.new_password, admin.id
        )
    except auth_service.UserNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except auth_service.InvalidInput as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error)) from error
