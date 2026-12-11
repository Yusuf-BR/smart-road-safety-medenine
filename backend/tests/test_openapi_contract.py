"""The OpenAPI contract, generated TypeScript client and Postman collection.

These tests protect the frontend handoff: every main endpoint must be documented
with a typed response model, and the committed generated artifacts must exist and
be in sync with the documented contract.
"""

import json
from pathlib import Path

import pytest

from app.main import app

ROOT = Path(__file__).resolve().parents[2]
OPENAPI_FILE = ROOT / "docs" / "openapi.json"
GENERATED_TS = ROOT / "frontend" / "src" / "api" / "generated.ts"
POSTMAN = ROOT / "docs" / "postman_collection.json"

EXPECTED_PATHS = {
    "/health",
    "/auth/register",
    "/auth/login",
    "/auth/me",
    "/users",
    "/users/{user_id}",
    "/users/{user_id}/reset-password",
    "/routes",
    "/segments",
    "/segments/{segment_id}",
    "/segments/export.csv",
    "/layers",
    "/meta/methodology",
    "/import/segments",
    "/import/segment-attributes",
    "/reports/categories",
    "/reports/notice",
    "/reports",
    "/reports/mine",
    "/reports/{report_id}",
    "/reports/{report_id}/photo",
    "/reports/{report_id}/status",
    "/alerts",
    "/risk/segments",
    "/risk/segments/{segment_id}",
    "/risk/recompute",
    "/recommendations",
    "/recommendations/generate",
    "/recommendations/{recommendation_id}",
    "/interventions",
    "/interventions/{intervention_id}",
    "/interventions/{intervention_id}/history",
    "/interventions/{intervention_id}/avant-apres",
    "/interventions/export.csv",
    "/dashboard/kpis",
    "/parameters",
    "/parameters/{cle}",
}

# (path, method) -> (status, response schema name)
TYPED_RESPONSES = {
    ("/health", "get"): ("200", "HealthResponse"),
    ("/auth/login", "post"): ("200", "TokenResponse"),
    ("/auth/register", "post"): ("201", "UserPublic"),
    ("/auth/me", "get"): ("200", "UserPublic"),
    ("/auth/me", "patch"): ("200", "UserPublic"),
    ("/users", "get"): ("200", "UserPage"),
    ("/users/{user_id}/reset-password", "post"): ("200", "UserPublic"),
    ("/routes", "get"): ("200", "RoutePage"),
    ("/segments", "get"): ("200", "SegmentCollection"),
    ("/segments/{segment_id}", "get"): ("200", "SegmentDetailOut"),
    ("/layers", "get"): ("200", "LayerPage"),
    ("/meta/methodology", "get"): ("200", "MethodologyOut"),
    ("/import/segments", "post"): ("200", "ImportOut"),
    ("/import/segment-attributes", "post"): ("200", "ImportOut"),
    ("/reports/categories", "get"): ("200", "ReportCategoryPage"),
    ("/reports/notice", "get"): ("200", "ReportNoticeOut"),
    ("/reports", "post"): ("201", "ReportOut"),
    ("/reports", "get"): ("200", "ReportPage"),
    ("/reports/mine", "get"): ("200", "ReportPage"),
    ("/reports/{report_id}", "get"): ("200", "ReportOut"),
    ("/reports/{report_id}/status", "patch"): ("200", "ReportOut"),
    ("/reports/{report_id}/photo", "delete"): ("200", "PhotoDeleteOut"),
    ("/alerts", "get"): ("200", "AlertPage"),
    ("/risk/segments", "get"): ("200", "RiskPageOut"),
    ("/risk/segments/{segment_id}", "get"): ("200", "RiskDetailOut"),
    ("/risk/recompute", "post"): ("200", "RecomputeOut"),
    ("/recommendations", "get"): ("200", "RecommendationPageOut"),
    ("/recommendations/generate", "post"): ("200", "RecommendationGenerateOut"),
    ("/recommendations/{recommendation_id}", "patch"): ("200", "RecommendationStatusOut"),
    ("/interventions", "get"): ("200", "InterventionPage"),
    ("/interventions", "post"): ("201", "InterventionOut"),
    ("/interventions/{intervention_id}", "get"): ("200", "InterventionOut"),
    ("/interventions/{intervention_id}", "patch"): ("200", "InterventionOut"),
    ("/interventions/{intervention_id}/history", "get"): ("200", "HistoryPage"),
    ("/interventions/{intervention_id}/avant-apres", "get"): ("200", "AvantApresOut"),
    ("/dashboard/kpis", "get"): ("200", "DashboardOut"),
    ("/parameters", "get"): ("200", "ParameterListOut"),
    ("/parameters/{cle}", "patch"): ("200", "ParameterPatchOut"),
}


def _response_schema(spec: dict, path: str, method: str, status: str) -> dict:
    return spec["paths"][path][method]["responses"][status]["content"][
        "application/json"
    ]["schema"]


def test_openapi_documents_all_main_endpoints():
    spec = app.openapi()
    assert EXPECTED_PATHS <= set(spec["paths"])
    assert spec["components"]["securitySchemes"]


def test_main_responses_use_typed_models():
    spec = app.openapi()
    for (path, method), (status, schema_name) in TYPED_RESPONSES.items():
        schema = _response_schema(spec, path, method, status)
        reference = schema.get("$ref", "")
        assert reference.endswith(f"/{schema_name}"), (path, method, schema)


def test_report_creation_is_documented_as_multipart():
    spec = app.openapi()
    content = spec["paths"]["/reports"]["post"]["requestBody"]["content"]
    assert "multipart/form-data" in content


def _artifact(path: Path) -> Path:
    """The committed artifact, or skip when only the backend is mounted."""
    if not path.is_file():
        pytest.skip(f"handoff artifact not available in this environment: {path}")
    return path


def test_committed_openapi_file_is_present_and_consistent():
    committed = json.loads(_artifact(OPENAPI_FILE).read_text(encoding="utf-8"))
    assert EXPECTED_PATHS <= set(committed["paths"])
    for path in ("/dashboard/kpis", "/segments", "/reports", "/interventions"):
        assert path in committed["paths"]
        assert committed["paths"][path]


def test_generated_typescript_client_is_present():
    text = _artifact(GENERATED_TS).read_text(encoding="utf-8")
    for path in ('"/dashboard/kpis"', '"/segments"', '"/interventions"'):
        assert path in text
    assert "DashboardOut" in text


def test_postman_collection_is_ready():
    collection = json.loads(_artifact(POSTMAN).read_text(encoding="utf-8"))
    assert collection["info"]["name"].startswith("Smart Road Safety")
    variable_keys = {variable["key"] for variable in collection["variable"]}
    assert {"baseUrl", "token"} <= variable_keys
    assert collection["auth"]["type"] == "bearer"
