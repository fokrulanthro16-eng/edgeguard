# Contributing to EdgeGuard

Thanks for considering a contribution. EdgeGuard is a privacy tool first -- every change should be evaluated against "does this add any way for data to leave the local machine" before anything else.

## Development setup

Follow [docs/INSTALL.md](docs/INSTALL.md) to get both the backend and frontend running locally. In short:

```bash
# backend
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pre-commit install

# frontend
cd frontend && npm install
```

## Coding standards

### Backend (Python)

- Python 3.12, type-hinted throughout. `mypy` runs in CI.
- Formatting via `black`, import ordering via `ruff` (both run through `pre-commit`).
- Follow the existing hexagonal layering (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)): domain code (`app/domain`) must not import from `app/api`, `app/infra`, or any third-party infra library. Services depend on abstract repository/detector interfaces, never on concrete infra classes directly -- wire concrete implementations through `app/core/di.py`.
- Heavy optional dependencies (`cv2`, `mss`, `pytesseract`) must be imported lazily, inside the function that uses them, so the app and test suite keep working without them installed. The detection engine (`app/detectors`) has no optional dependencies at all.
- Never persist, log, or broadcast `Match.value` (the raw matched string) -- only `Match.redacted()`. This is a hard rule, not a style preference; see [docs/SECURITY.md](docs/SECURITY.md).
- New API routes: define a Pydantic v2 schema in `app/api/schemas.py`, keep the route handler thin (resolve services via `Depends`, translate DTOs), put actual logic in a service.

### Frontend (TypeScript)

- Strict mode is on (`noUncheckedIndexedAccess` included) -- `npm run typecheck` must be clean.
- `npm run lint` (ESLint flat config) must be clean.
- New UI primitives follow the existing ShadCN-style pattern in `components/ui`: Radix primitive + `class-variance-authority` variants + `cn()` from `lib/utils.ts`.
- Server state lives in Zustand stores (`store/*`), not component state, when it needs to survive navigation or be shared across components.
- Any new outbound network call must target `127.0.0.1` (the configured backend origin) -- nothing else. If you add a new external host anywhere (a font, an API, a CDN script), that's a sign the change doesn't belong in this project, not a CSP entry to add.

## Tests

Both test suites should pass before opening a PR:

```bash
cd backend && python -m pytest -q
cd frontend && npm run typecheck && npm run lint && npm run test
```

New detectors (`app/detectors`) need unit tests covering true positives, true negatives, and at least one adversarial/edge case (e.g. a Luhn-invalid card-shaped number should NOT be flagged as high-confidence). New API routes need a test using the existing fixture-based fake services pattern (see `backend/tests/`).

## Commit / PR process

1. Fork and branch from `main`.
2. Keep PRs focused -- one feature or fix per PR.
3. Write a clear PR description: what changed and why. Link any related issue.
4. Ensure `pre-commit run --all-files` and both test suites pass.
5. A maintainer will review; expect feedback on architectural boundaries (domain/service/infra separation) even if the code otherwise works, since that separation is what keeps this codebase testable and auditable.

## Reporting bugs / requesting features

Open a GitHub issue. For anything security-sensitive, see the responsible disclosure process in [docs/SECURITY.md](docs/SECURITY.md) instead of a public issue.

## Adding a new sensitive-data category

This is a common and welcome contribution. The pattern:

1. Add the new value to `SensitiveDataType` in `app/domain/enums.py`.
2. Add a compiled pattern (and, if applicable, a structural validator like `luhn_check`) in `app/detectors/regex_patterns.py`.
3. Wire scoring/confidence behavior in `app/detectors/heuristics.py` if the new type needs anything beyond default regex-confidence.
4. Add the label to `DATA_TYPE_LABELS` in `frontend/lib/types.ts` and to the settings toggle grid.
5. Add unit tests with realistic (but synthetic -- never real) example values, including near-miss negatives.
