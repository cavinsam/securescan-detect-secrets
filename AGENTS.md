# Agents.md — Instructions for the AI Coding Agent (Antigravity)

Read this file fully before writing any code. When anything here conflicts with your own habits, this file wins.

---

## 1. Project Overview

**CYBER-137 — Detecting Secrets Across Version Control History and Live Systems** is a web application plus scanning pipeline that:

1. **Detects** secrets in a repository's current files **and** its full Git history (all branches).
2. **Validates** whether each detected credential is still live: `Active`, `Inactive`, or `Unknown`.
3. **Rotates/Revokes** confirmed-active credentials, **only** in researcher-owned sandbox accounts or a mock provider.
4. **Verifies** independently that the old credential no longer works, and records an append-only evidence chain.

Core idea: *deleting a secret from a file is not remediation; the credential must be proven dead.*

## 2. Primary Goal

Deliver a **complete, demonstrable end-to-end workflow** (Detect → Validate → Rotate/Revoke → Verify) with an operator UI, an evaluation harness and evidence. A dashboard alone, a notebook, or a single function is **not** a finished result.

## 3. Source-of-Truth Documents

Priority order when requirements conflict:
1. `docs/source/CYBER-137.pdf` (charter) — IDs: FR-1…7, NFR-1…6, AC-1…4, KPI-1…6, NT-1…5, O2…O5, D1…D7
2. `docs/PRD.md` — product requirements (FR-001…)
3. `docs/Architecture.md` — technical design
4. `docs/Design-System.md` — UI rules
5. `docs/source/SecureScan_Visual_Research_Paper.docx`, `docs/source/base_paper.pdf` — research context

Do **not** invent requirements. If something is missing or contradictory, add it to `docs/OPEN_QUESTIONS.md` and continue with the most conservative (safest, narrowest) interpretation. Ask the human only if a requirement truly blocks you.

## 4. Tech Stack

- **Frontend:** Next.js (App Router) + React + TypeScript (strict) + Tailwind CSS + shadcn/ui + TanStack Query/Table + react-hook-form + zod + Recharts + lucide-react
- **Backend:** Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic
- **Workers/queue:** Celery + Redis
- **DB:** PostgreSQL 15+
- **Detection:** native engine + wrappers for Gitleaks and TruffleHog (version-pinned binaries)
- **Tests:** pytest, pytest-asyncio, hypothesis (rules), Vitest + React Testing Library, Playwright (E2E), axe-core
- **Tooling:** ruff, mypy, eslint, prettier, pre-commit, Docker/docker-compose

If you must deviate (e.g., Node backend), record an ADR in `docs/adr/` and keep the same layering.

## 5. Folder Structure

```
cyber-137/
├─ AGENTS.md                      # this file (also keep a copy as Agents.md if required by tool)
├─ docs/
│  ├─ PRD.md  Architecture.md  Design-System.md  OPEN_QUESTIONS.md
│  ├─ adr/                        # architecture decision records
│  └─ source/                     # charter, papers (read-only)
├─ backend/
│  ├─ pyproject.toml  alembic.ini
│  ├─ app/
│  │  ├─ main.py                  # FastAPI app factory
│  │  ├─ core/                    # config, security, logging (redaction), errors, deps
│  │  ├─ api/v1/                  # routers: auth, users, repositories, scans, findings, rules, alerts, reports, evaluation, audit, settings, health
│  │  ├─ schemas/                 # Pydantic request/response models
│  │  ├─ services/                # business logic (one module per domain)
│  │  ├─ repositories/            # DB access only
│  │  ├─ models/                  # SQLAlchemy models
│  │  ├─ engine/                  # detection engine (pure; no DB/HTTP)
│  │  │  ├─ base.py  native/  gitleaks.py  trufflehog.py  registry.py
│  │  │  ├─ rules/                # rule definitions + fixtures for tests
│  │  │  └─ normalizer.py  fingerprint.py  masking.py  entropy.py
│  │  ├─ git/                     # safe git access: refs, commits, blobs, diffs
│  │  ├─ providers/               # adapters: base.py, mock.py, <sandbox_provider>.py, egress guard
│  │  ├─ evidence/                # hash-chained evidence + audit writers, verifier
│  │  ├─ workers/                 # celery app + tasks (thin; call services)
│  │  ├─ risk/                    # scoring
│  │  └─ cli.py                   # reproducible reference/validation/eval commands
│  ├─ migrations/
│  └─ tests/  unit/ integration/ security/ evaluation/ fixtures/
├─ frontend/
│  ├─ app/  components/ui/  components/domain/  features/  lib/  styles/
│  └─ tests/ e2e/
├─ evaluation/                    # fixture repos (synthetic), ground truth, runbooks, reports
├─ infra/                         # docker-compose, Dockerfiles, nginx, egress proxy config
├─ scripts/                       # make targets, runbook, repro scripts
├─ .env.example                   # placeholders only
├─ .gitignore  .pre-commit-config.yaml  Makefile  README.md
```

## 6. Coding Standards

**General**
- Small, single-purpose functions and modules; prefer composition; explicit types everywhere.
- No dead code, no commented-out blocks, no TODOs without an issue reference or an entry in `docs/OPEN_QUESTIONS.md`.
- Validate all external input at the boundary (Pydantic/zod). Never trust repository content, provider responses, or UI input.
- No business logic in controllers or React components.

**Python:** PEP 8 via ruff; type hints required and `mypy --strict` clean for `engine/`, `providers/`, `evidence/`, `risk/`; docstrings on public functions; use `pathlib`; no bare `except`; no `print` (use structured logger); no mutable default args.

**TypeScript:** `strict: true`; no `any` (use `unknown` + zod); functional components + hooks; colocate feature code in `features/<module>`; use the typed API client; no direct `fetch` in components.

**SQL/DB:** all schema changes via Alembic migrations; never edit applied migrations; use parameterized queries only.

## 7. Naming Conventions

| Thing | Convention | Example |
|-------|-----------|---------|
| Python modules/functions/vars | `snake_case` | `scan_service.py`, `compute_risk_score` |
| Python classes | `PascalCase` | `NativeEngine`, `ProviderAdapter` |
| Constants/env vars | `UPPER_SNAKE_CASE` | `FINGERPRINT_KEY` |
| TS files (components) | `PascalCase.tsx` | `SeverityBadge.tsx` |
| TS files (non-component) | `kebab-case.ts` | `api-client.ts` |
| TS vars/functions | `camelCase`; types `PascalCase` | `useFindings`, `FindingDto` |
| DB tables | plural `snake_case` | `finding_locations` |
| REST paths | plural nouns, kebab-case | `/api/v1/audit-logs` |
| Rule keys | `provider-secrettype` | `aws-access-key-id` |
| Branches | `feat/FR-006-history-scan`, `fix/…`, `chore/…` | |
| Requirement refs in code | comment/docstring `# FR-006` | |

## 8. Git Commit Conventions

Conventional Commits with requirement ID in scope:
```
feat(scan): add all-branch history walker (FR-006)
fix(validation): treat HTTP 429 as Unknown (FR-011)
test(engine): add negative samples for generic password rule (FR-016)
docs(adr): record engine-comparison decision
```
Types: `feat, fix, test, docs, refactor, chore, perf, ci, build, security`. One logical change per commit; imperative mood; ≤ 72 chars subject. Never commit generated artifacts, `.env`, real secrets, or fixture secrets that are not clearly synthetic.

## 9. Environment Variables

Provide all in `.env.example` with **placeholder values only**. Load via `pydantic-settings`; app must fail fast with a clear error when a required variable is missing.

```
# Core
APP_ENV=dev                       # dev | lab | demo
APP_BASE_URL=http://localhost:3000
API_BASE_URL=http://localhost:8000
# Database / queue
DATABASE_URL=postgresql+psycopg://cyber137:CHANGE_ME@localhost:5432/cyber137
REDIS_URL=redis://localhost:6379/0
# Security keys (generate locally; never commit)
JWT_SECRET=CHANGE_ME_LONG_RANDOM
FINGERPRINT_KEY=CHANGE_ME_LONG_RANDOM       # HMAC key for secret fingerprints
VAULT_MASTER_KEY=CHANGE_ME_BASE64_32B       # AES-256-GCM key for short-TTL encrypted blobs
SESSION_COOKIE_SECURE=false                 # true outside local dev
# Bootstrap
ADMIN_EMAIL=admin@example.test
ADMIN_INITIAL_PASSWORD=CHANGE_ME
# Scanning
WORKSPACE_DIR=./.workspaces
GITLEAKS_BIN=gitleaks
GITLEAKS_VERSION=PIN_ME
TRUFFLEHOG_BIN=trufflehog
TRUFFLEHOG_VERSION=PIN_ME
MAX_FILE_SIZE_KB=1024
SCAN_TIMEOUT_SECONDS=3600
# Providers (sandbox / test accounts ONLY)
PROVIDER_ALLOWLIST_HOSTS=api.mock-provider.local
MOCK_PROVIDER_ENABLED=true
SANDBOX_PROVIDER_TOKEN=CHANGE_ME             # only for researcher-owned sandbox account
# Notifications (dev)
SMTP_HOST=localhost
SMTP_PORT=1025
ALERT_WEBHOOK_URL=
# Frontend
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
```
Rules: never log env values; never print the settings object; `.env` is git-ignored; CI uses its own secret store.

## 10. How to Run Locally

```bash
cp .env.example .env            # fill in local-only values
make up                         # docker compose: postgres, redis, mailhog, api, worker, frontend
make migrate                    # alembic upgrade head
make seed                       # roles + admin user from env + built-in rules
# without Docker
cd backend && pip install -e ".[dev]" && uvicorn app.main:app --reload
cd backend && celery -A app.workers.celery_app worker -l info
cd frontend && npm install && npm run dev
```
Open `http://localhost:3000`. API docs at `http://localhost:8000/docs`.
Reference scan of a fixture: `python -m app.cli reference-scan --fixture fx-history-01` (prints TP/FP/FN against the oracle).

## 11. How to Run Tests

```bash
make test                       # all
cd backend && pytest -q                         # unit + integration
cd backend && pytest tests/security -q          # leak, authz, SSRF, path traversal
cd backend && pytest tests/evaluation -q        # fixtures + metrics + NT-1..NT-5
cd backend && ruff check . && mypy app/engine app/providers app/evidence app/risk
cd frontend && npm run lint && npm run typecheck && npm test
cd frontend && npx playwright test              # E2E (requires `make up`)
```
All must pass before a task is "done".

## 12. How to Add a New Feature

1. Find the requirement ID in `docs/PRD.md` (and charter ref). Quote it in your plan.
2. Read the matching sections of `Architecture.md` and `Design-System.md`.
3. Write a short plan (files to change, tests to add). Keep the change to **one module/feature**.
4. Add/adjust DB model + Alembic migration → repository → service → schema → router → worker task (if async).
5. Add frontend feature under `features/<module>` using existing components.
6. Write tests (unit, integration, and security tests if it touches secrets/authz).
7. Update docs (`PRD` traceability or `Architecture` if behaviour changed) and the OpenAPI client.
8. Run lint, types, tests. Commit with the requirement ID.

## 13. How to Add a New API Endpoint

1. Define Pydantic request/response schemas in `app/schemas/`. Never return raw secrets; use `masked_preview` / `fingerprint`.
2. Add service function in `app/services/<domain>.py` (business rules, authorization checks that depend on data).
3. Add repository methods in `app/repositories/` if new queries are needed.
4. Add route in `app/api/v1/<domain>.py` with `Depends(require("<permission>"))`, pagination, and typed responses; map domain errors to RFC 7807.
5. Write audit entry via `AuditService` for any state-changing call.
6. Tests: success path, validation error, 401/403, not-found, and "no secret in response" test.
7. Regenerate OpenAPI types for the frontend (`npm run gen:api`).

## 14. How to Add a New UI Page or Component

1. Check `Design-System.md` for the component spec; reuse `components/ui` (shadcn) and `components/domain`.
2. Page file under `app/<route>/page.tsx`; data hooks in `features/<module>/hooks.ts`; presentational components in `features/<module>/components/`.
3. Implement loading, empty, error (and degraded where relevant) states.
4. Use tokens (Tailwind classes mapped to CSS variables). No raw hex, no ad-hoc spacing.
5. Accessibility: labels, keyboard operation, focus ring, ARIA per Design-System §10; run axe test.
6. Responsive: verify mobile (<640), tablet, desktop.
7. Status/severity/validity must use `SeverityBadge`, `ValidityBadge`, `MaskedSecret` — never custom text.
8. Add component test (RTL) and, for critical flows, a Playwright test.

## 15. How to Add a New Secret-Detection Rule

1. Add or choose a `secret_patterns` entry (key like `provider-secrettype`, category, optional `provider_id`).
2. Create the rule in `backend/app/engine/rules/<provider>.py` (or via the Rules UI → API) with: anchored regex, keywords, optional entropy bounds, path filters, base confidence.
3. Provide **at least 5 positive and 5 negative test strings** — synthetic only (build from obviously fake values or generate at test time). Include negatives for placeholders (`changeme`, `xxxx`, `sk_live_1111111111`), commit SHAs, templates (`-----BEGIN RSA KEY-----` without body), and docs examples.
4. Avoid generic suffix-only patterns (e.g., anything ending in `key|token`), unbounded `.*`, and nested quantifiers (ReDoS). Run the ReDoS test.
5. Do not rely on entropy alone for high confidence.
6. Register the rule in the registry; bump the rule version (rules are immutable per version).
7. Run `pytest tests/unit/engine -q` and the evaluation fixtures; record precision/recall change in the PR description.
8. If a provider validity check exists, add/extend the adapter and its mock responses (active, inactive, 429, timeout, ambiguous).

## 16. How to Handle Errors

- Raise domain exceptions (`app/core/errors.py`); a global handler converts them to RFC 7807 with `correlation_id`.
- Never leak stack traces, SQL, file paths of the host, or secrets in responses/logs.
- Workers: transient errors → retry with exponential backoff + jitter; permanent errors → mark `failed`/`degraded`, keep last valid state and partial results, raise an alert.
- **Fail-secure defaults (non-negotiable):** unreachable/unsupported/ambiguous provider ⇒ `Unknown` (never `Inactive`); failed remediation ⇒ finding stays open; scan incomplete ⇒ `history_covered=false` and never "clean"; verification error ⇒ unverified.
- Frontend: error boundaries per route; show Design-System error state with correlation ID and Retry.

## 17. Security Rules for the AI Agent (mandatory)

1. **Never hardcode real secrets.** Test fixtures use obviously synthetic values or values generated at test time. Mark fixtures `# synthetic`.
2. **Never commit `.env` files** or any file with credentials. `.env.example` has placeholders only. Confirm `.gitignore` before committing.
3. **Use environment variables** (via `core/config.py`) for every key, URL, and token.
4. **Mask detected secrets everywhere** — UI, API responses, logs, errors, evidence, audit, reports, notifications, test output. Store fingerprints (HMAC), not values.
5. **Do not expose sensitive repository data unnecessarily:** limit code context to a few masked lines; no full file downloads; respect RBAC.
6. **Follow secure coding practices:** parameterized SQL, input validation, output encoding, CSRF protection, secure headers, least privilege, rate limits, dependency pinning/audit, no `eval`/`exec`, no `shell=True` with user data, safe subprocess argument lists, path-traversal checks, size/time limits.
7. **Never execute code from scanned repositories.** Disable Git hooks. Treat all repo content as hostile.
8. **Provider calls:** only to allowlisted hosts; only for sandbox/mock accounts; only read-only validation endpoints; respect rate limits. Never test against real third-party credentials or accounts the team doesn't own. Never write code that exfiltrates, brute-forces, or abuses credentials.
9. **Never place raw secrets in job payloads, Redis keys, metrics labels, or exception messages.**
10. **Do not weaken** auth, RBAC, audit, evidence append-only triggers, or authorization flags (`authorized_for_testing`, sandbox allowlist) to make a test pass.
11. **Do not add dependencies** casually; justify each, pin versions, check licence and maintenance.
12. If you notice a real credential anywhere in the repo or your context, stop, report it, and do not copy it elsewhere.
13. **Team isolation is mandatory.** Every query on repositories, scans, findings, alerts, reports, evidence and reveal events must be filtered by the caller's team membership in the repository/service layer. Out-of-team objects return 404. Add a cross-team test for every new endpoint.
14. **Reveal is the only place plaintext secrets may leave the backend:** team_admin of the owning team only, password re-entry, mandatory reason, rate limit, `Cache-Control: no-store`, `reveal_events` + audit entry, notification to other team admins. Never add another path that returns plaintext. Platform admins and auditors must never be able to reveal.
15. Re-read old credentials from the Git object when needed; avoid storing them. Replacement credentials are stored only encrypted with the team key, shown once, then purged.

## 18. UI Rules

- Follow `Design-System.md` **strictly**: tokens, typography, spacing (4px scale), radii, elevation, components, accessibility.
- Maintain consistent spacing, colours, typography and component usage; do not invent new variants without updating the design system doc.
- Build responsive layouts (mobile-first; breakpoints `sm 640 / md 768 / lg 1024 / xl 1280`).
- Never show raw secrets; use `MaskedSecret`.
- `Unknown` validity is never styled as safe. "Removed from HEAD", "Present in history", "Credential Active", "Remediation verified" are four separate indicators.
- Rotate/Revoke actions use the Danger button + typed confirmation modal + SANDBOX chip.
- Every data view has loading, empty (with coverage statement), and error states.

## 19. Architecture Rules

- Follow `Architecture.md`.
- Keep **frontend, backend API, detection engine, providers, workers and database concerns separated**; dependency direction: controllers → services → repositories/engine/providers.
- `engine/` is pure: no DB, no HTTP, no global state; takes text/Git objects, returns matches.
- `providers/` is the only place that makes outbound network calls to credential services.
- Use service and repository layers; **no business logic in UI components or route handlers.**
- Evidence and audit tables are append-only (DB trigger + app role without UPDATE/DELETE). Never write code that updates or deletes them.
- Tasks are idempotent and carry IDs only.
- Team scoping lives in the repository/service layers (a `TeamScope` helper), never only in the UI.
- Keep validation (O3) separately runnable via CLI and testable without the UI.

## 20. Task Execution Rules

1. **Read the relevant requirement ID(s)** (PRD + charter ref) before implementing; cite them in your plan and commits.
2. **Implement one module or feature at a time.** Don't start the next module until the current one meets the Definition of Done.
3. Write clean, modular, reusable code; follow existing patterns.
4. Add validation and error handling to every boundary.
5. Add tests (unit first; integration/security where relevant).
6. **Ask for clarification only when a requirement is truly blocking**; otherwise record the assumption in `docs/OPEN_QUESTIONS.md` and proceed conservatively.
7. **Never remove or rewrite unrelated working code without permission.** Prefer minimal, surgical diffs; do not reformat unrelated files.
8. Don't fabricate results: metrics and KPI values come only from real runs; show "not yet measured" otherwise.
9. Keep PRs/changes small and reviewable; summarize what changed, why, tests run, and any follow-ups.
10. If you find a spec conflict (e.g., charter vs PRD), follow the priority order in §3 and note it.

## 21. Definition of Done (every feature)

- [ ] Linked requirement ID(s) implemented and acceptance criteria met.
- [ ] Code follows layering and naming rules; lint, formatting, and type checks pass.
- [ ] Input validation and error handling in place; fail-secure behaviour verified.
- [ ] Unit tests (and integration/security tests where applicable) added and passing.
- [ ] No raw secret appears in logs, API responses, UI, reports, evidence, or test output (leak test passes).
- [ ] Authorization enforced server-side and tested (403 for unauthorized roles; 404 for objects of other teams).
- [ ] Audit/evidence entries written for state-changing or security-relevant actions.
- [ ] UI (if any): matches Design-System, has loading/empty/error states, is responsive and keyboard/screen-reader accessible (axe passes).
- [ ] Docs updated (PRD traceability / Architecture / README / OpenAPI types).
- [ ] No `.env`, credentials or unrelated changes in the diff; commit message follows convention.
- [ ] Manually exercised the happy path and one failure path.

## 22. Suggested Initial Build Order

| # | Stage | Key outputs (PRD refs) | Exit check |
|---|-------|------------------------|-----------|
| 1 | **Project setup** | Monorepo, docker-compose, CI, lint/test tooling, config + redaction logger, `.env.example`, pre-commit with secret scan, base migrations | `make up` and `make test` run green on an empty app |
| 2 | **Authentication, roles and teams** | Users, global roles, teams, team members/team roles, team-scoped RBAC deps, lockout, audit service skeleton (FR-001, FR-002, FR-039, FR-047…FR-049) | Permission-matrix and cross-team isolation tests pass |
| 3 | **Dashboard layout** | App shell (sidebar, top bar, theme tokens), base components, empty dashboard states (Design-System) | axe + responsive checks pass |
| 4 | **Repository connection** | Repositories CRUD, authorization flag, provenance, safe workspace/clone (FR-003, FR-004) | Register fixture repo; unsafe paths rejected |
| 5 | **Git history scan** | Scan model, queue, ref/commit walker, coverage tracking, `history_covered` guard, CLI reference scan + oracle compare (FR-005…FR-010) | Historical-only secret in fixture is found; NT-2 test passes |
| 6 | **Secret detection engine** | Native engine, rule system, entropy, allowlists, fingerprint/mask, Gitleaks + TruffleHog wrappers, normalizer, engine comparison (FR-016…FR-021, FR-008) | Metrics on fixtures; ReDoS + leak tests pass |
| 7 | **Findings dashboard** | Findings list/filters, dashboard widgets, risk scoring (FR-022…FR-025) | Filters and pagination tested; severity ordering correct |
| 8 | **Finding details and status management** | Detail page, masked context, status workflow, FP feedback, audit (FR-026…FR-028) | Status transitions + reasons enforced |
| 9 | **Live-system scanning (validation, rotation, verification)** | Provider adapter framework, mock + one sandbox adapter, validity checks, remediation orchestrator, independent verification, evidence chain; optional config-snapshot scan (FR-011…FR-015, FR-029…FR-032) | End-to-end: historical secret → Active → rotated → verified dead; NT-1, NT-3 pass |
| 10 | **Alerts/reports** | Alerts, notifications (mock email/webhook), reports and exports, evidence report, evaluation report (FR-033…FR-036) | Reports contain no raw secrets |
| 11 | **Admin/settings** | Users/roles UI, providers & sandbox allowlist, masking/limits/retention, health/metrics, audit viewer + chain verify (FR-040…FR-042, NT-4, NT-5) | Tamper test is detected |
| 12 | **Testing, polish, deployment preparation** | Evaluation harness across representative/boundary/failure fixtures, AC-1…AC-4, KPI report, NT-1…NT-5, clean-environment rebuild script, docs, demo script, final security pass (FR-037, FR-038) | Scripted runbook reproduces results from a clean checkout |

Notes for stages 5–9: build the **reference** (history search) and the **contribution** (validity determination) as separately runnable and separately evaluated components, then integrate them; the charter requires both comparison and a complete workflow.

## 23. Quick Reference — Do / Don't

**Do:** cite requirement IDs; keep diffs small; mask everything; default to `Unknown` when unsure; write tests first for rules; keep `engine/` pure; update docs.
**Don't:** show or log raw secrets; call real third-party services with real credentials; skip history coverage checks; mark remediation verified from a rotation "200 OK"; style `Unknown` as safe; refactor unrelated code; commit `.env`; fabricate metrics.
