# Contributing

Short version of the working rules in `AGENTS.md`. Read `AGENTS.md` and
`docs/handoff.md` first.

## Branches and commits

- One feature per branch: `feature/<name>`; chores: `chore/<name>`.
- Branch from the latest integration branch (`main` once the backend stack is
  merged).
- Commit style: `type(scope): summary` (examples: `feat(reports): add alerts`,
  `fix(risk): clamp the density factor`, `docs: record decision D29`).
- Keep commits small and focused. Do not commit secrets or `.env`.
- Open a PR; one review is required before merging.

## Definition of done

A task is done when:

- [ ] the code is in `services/` (logic) and `api/` (thin router), not mixed;
- [ ] every new route uses `require_role(...)`;
- [ ] `backend/tests/test_<feature>.py` exists and passes;
- [ ] full `pytest` is green and coverage stays ≥ 90 %;
- [ ] `ruff check .` is clean (no diagnostics in the editor);
- [ ] `docs/decisions.md` is appended for any design choice;
- [ ] `docs/conformity.md` is updated for any CR touched;
- [ ] the API artifacts are regenerated if the contract changed;
- [ ] `cd frontend && npm run build` passes if the frontend changed.

## Commands

```bash
# backend tests (from backend/, with the test DB running)
pytest

# lint
ruff check .

# regenerate the API contract after a backend change (repo root)
docker compose exec -T api python scripts/export_openapi.py > docs/openapi.json

# regenerate TypeScript types
cd frontend && npm run generate:api && npm run typecheck

# regenerate Postman
npx --yes openapi-to-postmanv2 -s docs/openapi.json -o docs/postman_collection.json -p
python backend/scripts/finalize_postman.py
```

On PowerShell, use
`docker compose exec -T api python scripts/export_openapi.py | Set-Content -Encoding utf8 docs/openapi.json`.

## PR checklist

- [ ] tests green, coverage reported
- [ ] `ruff check .` and project diagnostics clean
- [ ] docs updated (decisions/conformity/api/README as relevant)
- [ ] no secret, no hard-coded economic parameter
- [ ] iRAP rules checked (CR-01…CR-14)

## Must not do

- Do not compute or modify Star Ratings (CR-02).
- Do not call the score a Star Rating or an accident probability (CR-03).
- Do not write `etoiles` or `segment_attribut` from a report endpoint (CR-14).
- Do not add ML/LLM to the score or the rules: they are deterministic by design.
- Do not hard-code weights, thresholds or economic values outside the versioned
  `parametre` table / seed.
- Do not add a feature outside the current task.
