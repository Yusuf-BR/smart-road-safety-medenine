"""Parameter endpoints (CR-07): current values, versioned change, history row."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.core.security import require_role
from app.models import Utilisateur
from app.schemas.parameter import ParameterListOut, ParameterPatchIn, ParameterPatchOut
from app.services import parametres as service
from app.services.risk import load_parameters

router = APIRouter(prefix="/parameters", tags=["paramètres"])

admin_only = require_role("admin")

# Parameters whose change invalidates the stored risk scores.
SCORE_PARAMETER_PREFIXES = ("poids_", "sous_poids_", "classe_borne_")
SCORE_PARAMETER_KEYS = {
    "v_bas",
    "v_haut",
    "cap_densite",
    "cap_signalements",
}


def _recompute_required(cle: str) -> bool:
    """True when a change to this parameter needs a new recompute."""
    return cle in SCORE_PARAMETER_KEYS or cle.startswith(SCORE_PARAMETER_PREFIXES)


@router.get("", response_model=ParameterListOut, summary="Lister les paramètres")
def list_parameters(
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(admin_only),
) -> dict:
    """Current value and version of every parameter."""
    return {"items": service.list_current(session)}


@router.patch(
    "/{cle}",
    response_model=ParameterPatchOut,
    summary="Créer une nouvelle version d'un paramètre",
)
def patch_parameter(
    cle: str,
    payload: ParameterPatchIn,
    session: Session = Depends(get_session),
    user: Utilisateur = Depends(admin_only),
) -> dict:
    """Append a new version + one history row. Weights must still sum to 100."""
    if service.get_parametre(session, cle) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"paramètre inconnu : {cle}")

    value = str(payload.valeur)
    if cle.startswith("poids_"):
        try:
            current = load_parameters(session)
            total = sum(
                float(row)
                for key, row in current.items()
                if key.startswith("poids_") and key != cle
            ) + float(value)
        except ValueError:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                "La valeur d'un poids doit être un nombre.",
            ) from None
        if abs(total - 100) > 1e-9:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                f"La somme des poids doit être 100 (obtenu : {total:g}).",
            )

    row = service.set_parametre(session, cle, value, utilisateur_id=user.id)
    session.commit()
    return {
        "cle": row.cle,
        "valeur": row.valeur,
        "version": row.version,
        "recompute_required": _recompute_required(cle),
    }
