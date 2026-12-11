"""Shared helpers for the citizen-report tests.

`post_report` sends a multipart form (or urlencoded form when there is no photo),
`segment_midpoint` gives a point exactly on a seeded segment, and the `make_*`
helpers build images with Pillow.
"""

from datetime import datetime
from io import BytesIO
import math

from PIL import Image
from sqlalchemy import text

from app.services import reports as reports_service
from app.services.parametres import set_parametre


def post_report(
    client,
    latitude,
    longitude,
    categorie="obstacles",
    description="Nid-de-poule important sur la chaussée.",
    consentement=True,
    photo=None,
    filename="photo.jpg",
    content_type="image/jpeg",
):
    """Create a report through the API. `consentement` is encoded as requested."""
    data = {
        "categorie": categorie,
        "description": description,
        "latitude": latitude,
        "longitude": longitude,
    }
    if consentement is not None:
        data["consentement"] = "true" if consentement else "false"
    if photo is None:
        return client.post("/reports", data=data)
    return client.post(
        "/reports",
        data=data,
        files={"photo": (filename, photo, content_type)},
    )


def segment_midpoint(session, code: str) -> tuple[float, float]:
    """(lon, lat) of the centroid of a seeded segment."""
    row = session.execute(
        text(
            "SELECT ST_X(ST_Centroid(geometrie)) AS lon, "
            "ST_Y(ST_Centroid(geometrie)) AS lat "
            "FROM segment WHERE code = :code"
        ),
        {"code": code},
    ).one()
    return float(row.lon), float(row.lat)


def offset_lat(lat: float, metres: float) -> float:
    """Latitude shifted north by roughly `metres` metres."""
    return lat + metres / 111_320.0


def offset_lon(lon: float, lat: float, metres: float) -> float:
    """Longitude shifted east by roughly `metres` metres (perpendicular to N-S roads)."""
    return lon + metres / (111_320.0 * math.cos(math.radians(lat)))


def make_jpeg(color=(200, 30, 30)) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (24, 24), color).save(buffer, format="JPEG")
    return buffer.getvalue()


def make_png(color=(30, 200, 30, 255)) -> bytes:
    buffer = BytesIO()
    Image.new("RGBA", (24, 24), color).save(buffer, format="PNG")
    return buffer.getvalue()


def jpeg_with_gps() -> bytes:
    """A JPEG carrying a GPS EXIF block, to prove it is stripped."""
    image = Image.new("RGB", (24, 24), (10, 20, 30))
    exif = Image.Exif()
    exif[0x8825] = {
        1: "N",
        2: (33.0, 52.0, 0.0),
        3: "E",
        4: (10.0, 30.0, 0.0),
    }
    buffer = BytesIO()
    image.save(buffer, format="JPEG", exif=exif)
    return buffer.getvalue()


def fix_clock(monkeypatch, moment: datetime) -> None:
    """Freeze the service clock (created_at, duplicate window, rate limit)."""
    monkeypatch.setattr(reports_service, "utcnow", lambda: moment)


def set_parameter(session, key: str, value: str) -> None:
    """Append a new version of a parameter and make it visible to the API."""
    set_parametre(session, key, value)
    session.commit()
