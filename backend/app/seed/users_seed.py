"""DEMO accounts seeded for the demonstration (labelled DEMO).

Passwords come from environment variables (`.env`), never from the code.
The seed is idempotent: an existing account is kept, and its hash is only
rewritten when the environment password no longer matches.
"""

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.models import Utilisateur
from app.services.auth import get_user_by_email, journal

DEMO_USERS = (
    {"nom": "Administrateur DEMO", "email": "admin@demo.tn", "role": "admin"},
    {"nom": "Responsable DEMO", "email": "responsable@demo.tn", "role": "responsable"},
    {"nom": "Citoyen DEMO", "email": "citoyen@demo.tn", "role": "citoyen"},
)


def demo_password(email: str) -> str:
    """Environment password of a DEMO account."""
    passwords = {
        "admin@demo.tn": settings.demo_admin_password,
        "responsable@demo.tn": settings.demo_responsable_password,
        "citoyen@demo.tn": settings.demo_citoyen_password,
    }
    return passwords[email]


def seed_users(session: Session) -> None:
    """Create the three DEMO accounts if needed."""
    for spec in DEMO_USERS:
        password = demo_password(spec["email"])
        user = get_user_by_email(session, spec["email"])
        if user is None:
            session.add(
                Utilisateur(
                    nom=spec["nom"],
                    email=spec["email"],
                    mot_de_passe_hache=hash_password(password),
                    role=spec["role"],
                    actif=True,
                )
            )
            session.flush()
            journal(session, "utilisateur", spec["email"], None, f"creation DEMO;role={spec['role']}")
            continue
        if not verify_password(password, user.mot_de_passe_hache):
            user.mot_de_passe_hache = hash_password(password)
            journal(session, "utilisateur", spec["email"], "mot_de_passe", "mot_de_passe régénéré")
        user.nom = spec["nom"]
        user.role = spec["role"]
