"""ORM models.

Importing this package registers every table on `app.core.db.Base`, which is
what `Base.metadata.create_all()` needs.
"""

from app.models.catalogue import ContreMesure, PlanReferenceIrap
from app.models.parametre import Historique, Parametre, SourceDonnee, Utilisateur
from app.models.recommandation import Intervention, Recommandation
from app.models.risque import AccidentAgrege, Risque
from app.models.segment import Etoiles, Route, Segment, SegmentAttribut
from app.models.signalement import AlerteSegment, Signalement

__all__ = [
    "AccidentAgrege",
    "AlerteSegment",
    "ContreMesure",
    "Etoiles",
    "Historique",
    "Intervention",
    "Parametre",
    "PlanReferenceIrap",
    "Recommandation",
    "Risque",
    "Route",
    "Segment",
    "SegmentAttribut",
    "Signalement",
    "SourceDonnee",
    "Utilisateur",
]
