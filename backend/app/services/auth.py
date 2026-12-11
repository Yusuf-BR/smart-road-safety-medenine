"""User logic: registration, login and administration (UT-01, UT-02, UT-08).

Every login attempt and every role or active-status change writes one
`historique` row. Passwords and tokens are never written to the journal.
"""

import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models import Historique, Utilisateur

PASSWORD_MIN_LENGTH = 8
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AuthError(Exception):
    """Base class of the user errors mapped to HTTP codes by the routers."""


class InvalidInput(AuthError):
    """The email or the password does not respect the rules."""


class EmailAlreadyUsed(AuthError):
    """The email is already registered (case-insensitive)."""


class InvalidCredentials(AuthError):
    """Unknown email, wrong password or inactive account. One generic error."""


class UserNotFound(AuthError):
    """No user with this id."""


class SelfModification(AuthError):
    """An admin cannot demote or deactivate their own account."""


def normalise_email(email: str) -> str:
    """Emails are stored lowercased and without surrounding spaces."""
    return email.strip().lower()


def validate_email(email: str) -> str:
    """Return the normalised email or raise `InvalidInput`."""
    normalised = normalise_email(email)
    if not EMAIL_PATTERN.match(normalised):
        raise InvalidInput("Adresse e-mail invalide.")
    return normalised


def validate_password(password: str) -> None:
    """At least 8 characters."""
    if len(password) < PASSWORD_MIN_LENGTH:
        raise InvalidInput("Le mot de passe doit contenir au moins 8 caractères.")


def get_user_by_email(session: Session, email: str) -> Utilisateur | None:
    """Case-insensitive lookup."""
    return session.scalars(
        select(Utilisateur).where(func.lower(Utilisateur.email) == normalise_email(email))
    ).first()


def get_user(session: Session, user_id: int) -> Utilisateur:
    """Load a user or raise `UserNotFound`."""
    user = session.get(Utilisateur, user_id)
    if user is None:
        raise UserNotFound("Utilisateur introuvable.")
    return user


def journal(
    session: Session,
    entite: str,
    identifiant: str,
    ancienne_valeur: str | None,
    nouvelle_valeur: str,
    utilisateur_id: int | None = None,
) -> None:
    """Append one traceability row (UT-08)."""
    session.add(
        Historique(
            entite=entite,
            identifiant=identifiant,
            ancienne_valeur=ancienne_valeur,
            nouvelle_valeur=nouvelle_valeur,
            utilisateur_id=utilisateur_id,
        )
    )


def create_user(
    session: Session,
    nom: str,
    email: str,
    password: str,
    role: str,
    acteur_id: int | None = None,
) -> Utilisateur:
    """Create an account with an explicit role (register and admin create)."""
    normalised = validate_email(email)
    validate_password(password)
    if get_user_by_email(session, normalised) is not None:
        raise EmailAlreadyUsed("Cette adresse e-mail est déjà utilisée.")
    user = Utilisateur(
        nom=nom.strip(),
        email=normalised,
        mot_de_passe_hache=hash_password(password),
        role=role,
        actif=True,
    )
    session.add(user)
    session.flush()
    journal(
        session,
        "utilisateur",
        str(user.id),
        None,
        f"creation;role={role};actif=1",
        acteur_id,
    )
    session.commit()
    session.refresh(user)
    return user


def register_citoyen(session: Session, nom: str, email: str, password: str) -> Utilisateur:
    """Public registration: the role is always `citoyen`."""
    return create_user(session, nom, email, password, role="citoyen", acteur_id=None)


def authenticate(session: Session, email: str, password: str) -> Utilisateur:
    """Check the credentials and journal the attempt.

    Unknown email, wrong password and inactive account raise the same error, so
    the endpoint does not reveal which accounts exist.
    """
    normalised = normalise_email(email)
    user = get_user_by_email(session, normalised)
    if user is None or not verify_password(password, user.mot_de_passe_hache):
        journal(session, "auth", normalised, None, "connexion refusée", None)
        session.commit()
        raise InvalidCredentials("Identifiants invalides.")
    if not user.actif:
        journal(session, "auth", normalised, "actif=1", "connexion refusée;actif=0", user.id)
        session.commit()
        raise InvalidCredentials("Identifiants invalides.")
    journal(session, "auth", normalised, None, "connexion réussie", user.id)
    session.commit()
    return user


def update_user(
    session: Session,
    user_id: int,
    acteur_id: int,
    role: str | None = None,
    actif: bool | None = None,
) -> Utilisateur:
    """Change the role and/or the active flag, one journal row per change.

    An admin cannot demote or deactivate their own account (HTTP 409).
    """
    user = get_user(session, user_id)
    if user.id == acteur_id:
        if role is not None and role != user.role:
            raise SelfModification("Un administrateur ne peut pas changer son propre rôle.")
        if actif is False:
            raise SelfModification("Un administrateur ne peut pas désactiver son propre compte.")

    if role is not None and role != user.role:
        journal(session, "utilisateur", str(user.id), f"role={user.role}", f"role={role}", acteur_id)
        user.role = role
    if actif is not None and actif != user.actif:
        journal(
            session,
            "utilisateur",
            str(user.id),
            f"actif={int(user.actif)}",
            f"actif={int(actif)}",
            acteur_id,
        )
        user.actif = actif

    session.commit()
    session.refresh(user)
    return user


def update_profile(
    session: Session,
    user: "Utilisateur",
    nom: str | None = None,
    current_password: str | None = None,
    new_password: str | None = None,
) -> "Utilisateur":
    """Self-service profile update (UT-06).

    A password change requires the current password. Role, e-mail and active flag
    cannot be changed here; the schema rejects extra fields. Passwords are never
    journaled.
    """
    changes: list[tuple[str, str | None, str]] = []

    if nom is not None:
        cleaned = nom.strip()
        if len(cleaned) < 2:
            raise InvalidInput("Le nom doit contenir au moins 2 caractères.")
        if cleaned != user.nom:
            changes.append(("nom", user.nom, cleaned))
            user.nom = cleaned

    if new_password is not None:
        if not current_password or not verify_password(
            current_password, user.mot_de_passe_hache
        ):
            raise InvalidInput("Mot de passe actuel incorrect.")
        validate_password(new_password)
        user.mot_de_passe_hache = hash_password(new_password)
        changes.append(("mot_de_passe", None, "modifié"))

    for field, old, new in changes:
        journal(
            session,
            "utilisateur",
            str(user.id),
            f"{field}={old}" if old else None,
            f"{field}={new}",
            user.id,
        )

    session.commit()
    session.refresh(user)
    return user


def reset_password(
    session: Session, user_id: int, new_password: str, acteur_id: int
) -> "Utilisateur":
    """Admin-assisted password reset (UT-07; no e-mail service in version 1)."""
    validate_password(new_password)
    user = get_user(session, user_id)
    user.mot_de_passe_hache = hash_password(new_password)
    journal(
        session,
        "utilisateur",
        str(user.id),
        "mot_de_passe",
        "mot_de_passe réinitialisé",
        acteur_id,
    )
    session.commit()
    session.refresh(user)
    return user
