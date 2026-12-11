"""Export the FastAPI OpenAPI schema.

Usage from the repository root:

    docker compose exec -T api python scripts/export_openapi.py > docs/openapi.json

On PowerShell, use:

    docker compose exec -T api python scripts/export_openapi.py | Set-Content -Encoding utf8 docs/openapi.json

Set `OPENAPI_OUTPUT=/app/openapi.json` to write a file instead of stdout.
"""

import json
import os
import sys
from pathlib import Path

# The script lives in backend/scripts; make `app` importable.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# The settings have no default secret: these values are only for schema export.
os.environ.setdefault("JWT_SECRET", "openapi-export-only")
os.environ.setdefault("DEMO_ADMIN_PASSWORD", "openapi-admin")
os.environ.setdefault("DEMO_RESPONSABLE_PASSWORD", "openapi-responsable")
os.environ.setdefault("DEMO_CITOYEN_PASSWORD", "openapi-citoyen")

from app.main import app  # noqa: E402


def main() -> None:
    payload = json.dumps(app.openapi(), ensure_ascii=False, indent=2)
    output = os.environ.get("OPENAPI_OUTPUT")
    if output:
        Path(output).write_text(payload, encoding="utf-8")
        print(f"OpenAPI written to {output}")
    else:
        print(payload)


if __name__ == "__main__":
    main()
