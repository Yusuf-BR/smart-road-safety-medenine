"""Report photos: format, size, metadata stripping, visibility and deletion."""

import string
from io import BytesIO
from pathlib import Path

from app.core.config import settings
from app.main import app
from app.models import Signalement
from fastapi.testclient import TestClient
from PIL import Image

from tests.report_helpers import (
    jpeg_with_gps,
    make_jpeg,
    make_png,
    post_report,
    segment_midpoint,
)


def _stored_report(session, report_id: int) -> Signalement:
    session.expire_all()
    return session.get(Signalement, report_id)


def test_valid_jpeg_and_png_are_accepted(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    client = client_as("citoyen")
    jpeg = post_report(client, lat, lon, photo=make_jpeg())
    assert jpeg.status_code == 201, jpeg.text
    assert jpeg.json()["has_photo"] is True

    png = post_report(
        client,
        lat,
        lon,
        photo=make_png(),
        filename="photo.png",
        content_type="image/png",
    )
    assert png.status_code == 201, png.text
    assert png.json()["has_photo"] is True


def test_a_file_larger_than_5_mb_is_rejected(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    huge = b"\xff\xd8\xff" + b"0" * (5 * 1024 * 1024 + 10)
    response = post_report(client_as("citoyen"), lat, lon, photo=huge)
    assert response.status_code == 413


def test_spoofed_files_are_rejected_by_content(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    client = client_as("citoyen")
    svg = b"<svg xmlns='http://www.w3.org/2000/svg'></svg>"
    text = b"this is not an image"
    assert (
        post_report(
            client, lat, lon, photo=svg, filename="evil.png", content_type="image/png"
        ).status_code
        == 422
    )
    assert (
        post_report(
            client, lat, lon, photo=text, filename="evil.jpg", content_type="image/jpeg"
        ).status_code
        == 422
    )


def test_exif_gps_is_stripped(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    source = jpeg_with_gps()
    assert 0x8825 in Image.open(BytesIO(source)).getexif()

    response = post_report(client_as("citoyen"), lat, lon, photo=source)
    assert response.status_code == 201, response.text
    report = _stored_report(session, response.json()["id"])

    path = Path(settings.upload_dir) / report.photo_path
    assert path.is_file()
    stored_exif = Image.open(path).getexif()
    assert 0x8825 not in stored_exif
    assert len(stored_exif) == 0


def test_the_stored_name_is_random_and_not_the_client_name(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    response = post_report(
        client_as("citoyen"), lat, lon, photo=make_jpeg(), filename="my-photo.jpg"
    )
    assert response.status_code == 201, response.text
    report = _stored_report(session, response.json()["id"])

    assert report.photo_path != "my-photo.jpg"
    stem = Path(report.photo_path).stem
    assert len(stem) == 32
    assert all(character in string.hexdigits.lower() for character in stem)


def test_photo_visibility_owner_and_staff_only(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    owner = client_as("citoyen")
    created = post_report(owner, lat, lon, photo=make_jpeg())
    assert created.status_code == 201, created.text
    report_id = created.json()["id"]

    response = owner.get(f"/reports/{report_id}/photo")
    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["content-type"].startswith("image/jpeg")

    assert client_as("responsable").get(f"/reports/{report_id}/photo").status_code == 200
    assert client_as("admin").get(f"/reports/{report_id}/photo").status_code == 200
    assert client_as("citoyen").get(f"/reports/{report_id}/photo").status_code == 404
    assert TestClient(app).get(f"/reports/{report_id}/photo").status_code == 401


def test_a_responsable_can_delete_the_photo(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    owner = client_as("citoyen")
    created = post_report(owner, lat, lon, photo=make_jpeg())
    assert created.status_code == 201, created.text
    report_id = created.json()["id"]

    report = _stored_report(session, report_id)
    path = Path(settings.upload_dir) / report.photo_path
    assert path.is_file()

    assert (
        client_as("citoyen").delete(f"/reports/{report_id}/photo").status_code == 403
    )
    response = client_as("responsable").delete(f"/reports/{report_id}/photo")
    assert response.status_code == 200, response.text
    assert response.json() == {"id": report_id, "has_photo": False}

    assert not path.exists()
    report = _stored_report(session, report_id)
    assert report.photo_path is None
    assert owner.get(f"/reports/{report_id}/photo").status_code == 404


def test_a_report_without_photo_returns_404(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    owner = client_as("citoyen")
    created = post_report(owner, lat, lon)
    assert created.status_code == 201, created.text
    report_id = created.json()["id"]
    assert owner.get(f"/reports/{report_id}/photo").status_code == 404
