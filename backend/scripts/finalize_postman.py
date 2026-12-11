"""Finalize the Postman collection generated from docs/openapi.json.

Run after regenerating the collection:

    npx --yes openapi-to-postmanv2 -s ../docs/openapi.json -o ../docs/postman_collection.json -p
    python backend/scripts/finalize_postman.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLLECTION = ROOT / "docs" / "postman_collection.json"

COLLECTION_DESCRIPTION = (
    "API de la plateforme Smart Road Safety – Médenine. "
    "Authentifiez-vous d'abord avec POST /auth/login : le jeton est enregistré "
    "dans la variable de collection `token`. Toutes les requêtes héritent de "
    "l'authentification Bearer."
)


def _strip_examples(items: list[dict]) -> None:
    for item in items:
        if "item" in item:
            _strip_examples(item["item"])
        item.pop("response", None)


def _find_login(items: list[dict]) -> dict | None:
    for item in items:
        if "item" in item:
            found = _find_login(item["item"])
            if found is not None:
                return found
        request = item.get("request") or {}
        path = (request.get("url") or {}).get("path") or []
        if request.get("method") == "POST" and path[-2:] == ["auth", "login"]:
            return item
    return None


def main() -> None:
    collection = json.loads(COLLECTION.read_text(encoding="utf-8"))
    collection.setdefault("info", {})
    collection["info"]["name"] = "Smart Road Safety – Médenine (API)"
    collection["info"]["description"] = COLLECTION_DESCRIPTION

    collection["variable"] = [
        {"key": "baseUrl", "value": "http://localhost:8000"},
        {"key": "token", "value": ""},
    ]
    collection["auth"] = {
        "type": "bearer",
        "bearer": [{"key": "token", "value": "{{token}}", "type": "string"}],
    }

    _strip_examples(collection.get("item", []))

    login = _find_login(collection.get("item", []))
    if login is not None:
        login["event"] = [
            {
                "listen": "test",
                "script": {
                    "type": "text/javascript",
                    "exec": [
                        "const body = pm.response.json();",
                        "if (body.access_token) {",
                        "  pm.collectionVariables.set('token', body.access_token);",
                        "}",
                    ],
                },
            }
        ]

    COLLECTION.write_text(
        json.dumps(collection, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Collection Postman finalisée : {COLLECTION}")


if __name__ == "__main__":
    main()
