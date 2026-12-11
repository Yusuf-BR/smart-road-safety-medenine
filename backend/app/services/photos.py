"""Citizen-report photos: validation, metadata stripping and storage (SC-08).

A photo is untrusted input and personal data. The declared content type and
client file name are never trusted:

* the real format is detected from the magic bytes then confirmed by Pillow;
* only JPEG and PNG are accepted (SVG, GIF, WebP and text are rejected);
* the image is re-encoded from its pixels into a brand-new image, which drops
  all metadata (including EXIF GPS) and neutralises polyglot files;
* it is stored under `UPLOAD_DIR` with a random UUID name.
"""

import io
import uuid
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from app.core.config import settings

MAX_PHOTO_BYTES = 5 * 1024 * 1024
MAX_PHOTO_PIXELS = 40_000_000

JPEG_MAGIC = b"\xff\xd8\xff"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


class PhotoTooLarge(Exception):
    """The photo exceeds the 5 MB limit."""


class InvalidPhoto(Exception):
    """The file is not a valid JPEG or PNG image."""


class PhotoNotFound(Exception):
    """No stored file for this report."""


def _detect_format(data: bytes) -> str | None:
    """Real format from the magic bytes, or None."""
    if data.startswith(JPEG_MAGIC):
        return "JPEG"
    if data.startswith(PNG_MAGIC):
        return "PNG"
    return None


def process_photo(data: bytes) -> str:
    """Validate, re-encode and store a photo; return the random stored name."""
    if len(data) > MAX_PHOTO_BYTES:
        raise PhotoTooLarge("La photo dépasse la taille maximale de 5 Mo.")

    detected = _detect_format(data)
    if detected is None:
        raise InvalidPhoto("Le fichier doit être une image JPEG ou PNG.")

    try:
        with Image.open(io.BytesIO(data)) as image:
            image.load()
            if image.format != detected:
                raise InvalidPhoto("Le contenu de l'image ne correspond pas au format annoncé.")
            if image.width * image.height > MAX_PHOTO_PIXELS:
                raise InvalidPhoto("Image trop grande (dimensions excessives).")

            mode = "RGB" if detected == "JPEG" else "RGBA"
            source = image.convert(mode)
            # A brand-new image holds no EXIF/metadata and no trailing data.
            clean = Image.new(mode, source.size)
            clean.paste(source)
    except (UnidentifiedImageError, OSError, ValueError) as error:
        raise InvalidPhoto("Image illisible ou corrompue.") from error

    buffer = io.BytesIO()
    if detected == "JPEG":
        clean.save(buffer, format="JPEG", quality=90)
        extension = ".jpg"
    else:
        clean.save(buffer, format="PNG")
        extension = ".png"

    filename = f"{uuid.uuid4().hex}{extension}"
    directory = Path(settings.upload_dir)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / filename).write_bytes(buffer.getvalue())
    return filename


def read_photo(filename: str) -> bytes:
    """Bytes of a stored photo, or raise PhotoNotFound."""
    path = Path(settings.upload_dir) / Path(filename).name
    if not path.is_file():
        raise PhotoNotFound("Photo introuvable.")
    return path.read_bytes()


def delete_photo(filename: str) -> None:
    """Delete a stored photo; a missing file is not an error."""
    path = Path(settings.upload_dir) / Path(filename).name
    path.unlink(missing_ok=True)


def media_type(filename: str) -> str:
    """Content type inferred from our own stored extension."""
    suffix = Path(filename).suffix.lower()
    if suffix in (".jpg", ".jpeg"):
        return "image/jpeg"
    if suffix == ".png":
        return "image/png"
    return "application/octet-stream"
