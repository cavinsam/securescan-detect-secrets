# Architecture.md — CYBER-137 Technical Architecture

Companion to PRD.md and Design-System.md. Requirement IDs (FR-xxx) refer to PRD.md.

---

## 0. Implementation Tiering (read first)

| Tier | Meaning | Items |
|------|---------|-------|
| **IMPLEMENT** (current version) | Real, tested code | Auth + team-scoped RBAC (teams, team admin, cross-team isolation); audited secret reveal; repo registration (local path / clone URL); working-tree + full-history scan across all branches; ≥ 2 detection engines behind one interface (e.g., Gitleaks + TruffleHog wrappers, plus native SecureScan rules); fingerprinting & masking; finding dedup/merge; rule + allowlist management; mock provider adapter; **one real sandbox provider adapter** (researcher-owned account); validity check (Active/Inactive/Unknown); rotate/revoke + independent verify; evidence store with hash chain; dashboard, findings, detail, alerts (in-app), reports (CSV/JSON/PDF-HTML), audit log, admin settings; evaluation harness (fixtures, metrics, NT-1…NT-5) |
| **MOCK / SIMPLIFY** | Stand-in behaviour, clearly labelled | Additional providers (simulated via mock adapter with configurable responses: active, inactive, rate-limited, timeout, ambiguous); email delivery (log to MailHog/console in dev); webhooks (send to local receiver); "live endpoint" scanning (accepts an uploaded config/env snapshot or a local test endpoint); PR scanning (diff between two local branches rather than a hosted PR); KMS (env-provided master key instead of cloud KMS) |
| **FUTURE** | Not built now | Hosted PR webhooks; org-wide GitHub/GitLab scanning; pre-commit and CI/CD gates; history rewriting/sanitization; OCR; ML false-positive classifier; SSO; multi-tenancy; more provider adapters; cloud storage scanners |

---

## 1. High-Level Architecture

```mermaid
flowchart LR
  subgraph Client
    UI[Next.js Web UI<br/>React + TS + Tailwind + shadcn]
  end

  subgraph API[Backend API - FastAPI]
    AUTH[Auth & RBAC]
    REST[REST Controllers]
    SVC[Service Layer]
    REPO[Repository Layer / ORM]
    AUD[Audit & Evidence Service]
  end

  subgraph Workers[Async Workers - Celery]
    SCAN[Repository Scanner<br/>Git history walker]
    DET[Detection Engines<br/>Native + Gitleaks + TruffleHog]
    NORM[Finding Normalizer<br/>fingerprint, dedup, mask]
    VAL[Credential Verifier<br/>Provider Adapters]
    REM[Remediation Orchestrator]
    VER[Independent Verifier]
    NOTI[Notifier]
  end

  subgraph Data
    PG[(PostgreSQL)]
    RD[(Redis<br/>queue + cache + rate limits)]
    WS[(Isolated workspace volume<br/>cloned repos, read-only mounts)]
    ES[(Evidence store<br/>append-only hash-chained table + files)]
  end

  subgraph External[Sandbox / Lab only]
    PROV[Provider test accounts<br/>+ Mock Provider]
    GIT[Test Git repos / fixtures]
  end

  UI -->|HTTPS JSON| REST
  REST --> AUTH --> SVC --> REPO --> PG
  SVC --> AUD --> ES
  SVC -->|enqueue| RD
  RD --> SCAN --> DET --> NORM --> PG
  NORM --> VAL --> PROV
  REM --> PROV
  VER --> PROV
  SCAN --> WS
  GIT --> WS
  SCAN & VAL & REM & VER --> AUD
  NOTI --> UI
```

**Separation of concerns (must be preserved in code):**
- `frontend/` — presentation only; no business rules.
- `backend/app/api` — HTTP controllers, validation (Pydantic), auth dependencies.
- `backend/app/services` — business logic/orchestration.
- `backend/app/repositories` — DB access only.
- `backend/app/engine` — detection engine (pure, no DB, no HTTP); unit-testable on strings and Git objects.
- `backend/app/providers` — provider adapters (network boundary).
- `backend/app/workers` — Celery tasks that call services.
- `backend/app/evidence` — append-only evidence + hash chain.

## 2. Technology Stack

| Layer | Choice | Reason |
|-------|--------|--------|
| Frontend | **Next.js 14+ (App Router), React, TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, TanStack Table, react-hook-form + zod, Recharts** | Matches Design-System.md |
| Backend | **Python 3.11 + FastAPI** (Pydantic v2, SQLAlchemy 2.x, Alembic) | Strong ecosystem for Git (GitPython/pygit2, subprocess to git), string-similarity, security tooling, test harness; easy async |
| Queue | **Redis + Celery** (or RQ/Arq if simpler) | Long-running scans, retries, scheduling |
| DB | **PostgreSQL 15+** | Relational integrity, JSONB for evidence, row-level triggers for append-only |
| Detection | Native engine (regex + keywords + entropy + allowlist) **plus** wrappers for **Gitleaks** and **TruffleHog** binaries (version-pinned) | Base paper: Gitleaks highest recall; TruffleHog verification & complementary coverage; two engines needed for charter O2 comparison |
| Git access | `git` CLI via subprocess (`git log --all`, `git rev-list --all`, `git show`, `git cat-file --batch`) with safe flags; optional pygit2 | History across all branches |
| Auth | Session cookie (HttpOnly, SameSite=Lax) **or** short-lived JWT access + rotating refresh; Argon2id password hashing | PRD FR-001 |
| Crypto | `cryptography` library: AES-256-GCM envelope encryption, HMAC-SHA-256 fingerprints | SEC-1/2 |
| Observability | structlog JSON logs, Prometheus metrics (`/metrics`), OpenTelemetry optional | NFR-O1 |
| Packaging | Docker + docker-compose | Clean-environment rebuild (AC-P4) |
| CI | GitHub Actions: lint, tests, dependency audit, self-scan with the project's own scanner | SEC-12 |

*(Alternative acceptable stack: Node.js/Express + BullMQ. If chosen, keep the same layering and module names.)*

## 3. Frontend Architecture

```
frontend/
  app/                       # Next.js App Router
    (auth)/login/
    (dashboard)/layout.tsx   # shell: sidebar + topbar
    (dashboard)/page.tsx     # dashboard
    repositories/ scans/ findings/ findings/[id]/ remediation/
    rules/ alerts/ reports/ evaluation/ audit-log/ settings/
  components/ui/             # shadcn primitives (tokens from Design-System.md)
  components/domain/         # SeverityBadge, ValidityBadge, MaskedSecret, LifecycleStepper, CodeContext...
  features/<module>/         # hooks, api calls, forms, view-models per module
  lib/api-client.ts          # typed fetch wrapper, error mapping, CSRF
  lib/auth.ts                # session helper, role guards
  lib/format.ts              # time, SHA, masking helpers (never unmask)
  styles/globals.css         # tokens
```
Rules: data fetching with TanStack Query; server state in the query cache, UI state local; route guards by role; all API types generated from the OpenAPI schema (`openapi-typescript`); no secrets in client storage; strict CSP headers.

## 4. Backend Architecture

Layers: **Controller → Service → Repository → DB**, with domain modules:
`auth, users, repositories, scans, engine, findings, validation (providers), remediation, evidence, rules, alerts, reports, evaluation, audit, settings, health`.

- **Dependency rule:** controllers call services; services call repositories, engine, providers; engine and providers never import from controllers.
- **Idempotency:** every scan/validation/rotation task has an idempotency key; re-runs don't duplicate findings.
- **Config:** `pydantic-settings` reading env vars; validated at startup; fail fast (NFR-M1).
- **Errors:** domain exceptions mapped to RFC 7807 problem+json (see §17).

### 4.1 Core interfaces (Python)

```python
class DetectionEngine(Protocol):
    name: str
    version: str
    def scan_blob(self, text: str, ctx: BlobContext) -> list[RawMatch]: ...
    def scan_repo(self, repo_path: Path, opts: ScanOptions) -> Iterator[RawMatch]: ...  # engines may override with native history scan

class ProviderAdapter(Protocol):
    provider_id: str
    def supports(self, finding: NormalizedFinding) -> bool: ...
    def validate(self, secret: SecretHandle) -> ValidationResult        # Active | Inactive | Unknown (+ reason)
    def rotate(self, secret: SecretHandle) -> RotationResult            # revoke or create-new-then-revoke-old
    def verify_revoked(self, secret: SecretHandle) -> VerificationResult  # independent re-test of OLD credential
    def verify_replacement(self, new_secret: SecretHandle) -> VerificationResult  # optional
```
`SecretHandle` wraps the raw value in a object whose `__repr__/__str__/__reduce__` never reveal it; value accessible only via `.use(callback)` to keep scope tight.

## 5. Database Schema (PostgreSQL)

Conventions: `id UUID PK (uuid7)`, `created_at/updated_at timestamptz`, soft-delete only where stated. Enums as PG enums or checked text.

### 5.1 Entities

**users** — `id, email (unique, citext), password_hash, display_name, role_id FK→roles, is_active, failed_login_count, locked_until, last_login_at, created_at`
Idx: unique(email); (role_id).

**roles** — `id, name (platform_admin|auditor|user; unique), permissions JSONB`
Global roles only. Seed with 3 roles. Team-level permissions come from `team_members.team_role`.

**teams** — `id, name (unique), description, project_name, reveal_enabled bool default true, secret_target JSONB NULL (where replacement credentials are delivered, e.g. sandbox secret store ref), created_by, created_at, archived_at`
Idx: unique(name).

**team_members** — `id, team_id FK, user_id FK, team_role (team_admin|developer|team_viewer), added_by FK, created_at`
Idx: unique(team_id, user_id); (user_id). Constraint (enforced in service + deferred trigger): every active team has ≥ 1 `team_admin`.

**secret_vault** — `id, team_id FK, finding_id FK, kind (replacement_credential|old_credential_for_verification), ciphertext bytea, nonce bytea, key_version int, expires_at, revealed_at NULL, revealed_by NULL, purged_at NULL`
AES-256-GCM, encrypted with the team's data key (DEK); DEKs are stored wrapped by the master key (KEK from env/secret manager, KMS in future). Idx: (finding_id); (expires_at).

**reveal_events** (append-only, also mirrored into `audit_logs`) — `id, team_id, finding_id, actor_id, actor_team_role, reason text NOT NULL, source (git_object|vault), ip, user_agent_hash, occurred_at, shown_for_seconds`

**repositories** — `id, name, team_id FK→teams NOT NULL, source_type (local_path|clone_url|fixture), location, default_branch, authorized_for_testing bool NOT NULL default false, visibility (private|public|synthetic), provenance JSONB (source_url, access_date, license/permission, owner/custodian, fixture_id), clone_credential_enc bytea NULL, head_sha, commit_count, branch_count, size_bytes, created_by FK→users, created_at, archived_at`
Idx: unique(location); (authorized_for_testing).

**scans** — `id, repository_id FK, type (current_tree|history|diff|config_snapshot), engines text[], status (queued|running|completed|failed|cancelled|degraded), history_covered bool, commits_scanned int, branches_scanned int, files_scanned int, started_at, finished_at, requested_by FK, config_hash, tool_versions JSONB, resource_envelope JSONB, error JSONB, progress JSONB, created_at`
Idx: (repository_id, created_at desc); (status).
Invariant: `history_covered = true` only when every reachable commit from every ref was processed (guards NT-2).

**commits** — `id, repository_id FK, sha (40/64 hex), author_name, author_email_hash, authored_at, committer_at, message_summary (≤200 chars, secrets-masked), parent_shas text[], refs text[] (branches/tags containing it)`
Idx: unique(repository_id, sha); (authored_at).

**secret_patterns** (rule library entries) — `id, key (e.g. "aws-access-key-id"), name, secret_type, category (private_key|api_key_secret|auth_key_token|generic_secret|db_server_url|password|username|other), provider_id NULL, description, source (native|gitleaks_import|custom), created_at`
Idx: unique(key).

**rules** — `id, pattern_id FK→secret_patterns, version int, regex text, keywords text[], path_filter text NULL, entropy_min numeric NULL, entropy_charset text NULL, context_window int, confidence_base numeric, enabled bool, test_cases JSONB (positive/negative), created_by, created_at, supersedes_rule_id NULL`
Idx: unique(pattern_id, version); (enabled).
Rules are immutable per version; editing creates a new version.

**allowlists** — `id, scope (global|repository), repository_id NULL, match_type (fingerprint|path_glob|rule|regex), value, reason NOT NULL, owner_id FK→users, expires_at NULL, created_at`

**findings** — `id, repository_id FK, scan_first_seen_id FK, scan_last_seen_id FK, fingerprint (HMAC-SHA256 hex), secret_type, category, rule_id FK, rule_version, engines text[], confidence numeric, masked_preview text (e.g. "ghp_••••a9F2"), in_head bool, in_history bool, historical_only bool GENERATED, first_commit_id FK→commits, first_seen_at, workflow_status (open|in_review|remediating|remediated_verified|false_positive|accepted_risk|reopened), validity_status (active|inactive|unknown|not_checked), validity_checked_at, provider_id NULL, risk_score smallint, severity (critical|high|medium|low|info), risk_breakdown JSONB, remediation_verified bool, assigned_to FK NULL, notes_encrypted? (no), created_at, updated_at`
Idx: unique(repository_id, fingerprint); (severity, workflow_status); (validity_status); (historical_only); (repository_id, created_at desc); GIN on engines.
Constraint: `remediation_verified = true` requires an evidence row of type `verification_passed`.

**finding_locations** — `id, finding_id FK, commit_id FK, file_path, line_start, line_end, branch_refs text[], change_type (added|removed|modified|present), context_masked text, engine, rule_id, detected_scan_id FK`
Idx: (finding_id); (commit_id); (file_path).

**validation_results** — `id, finding_id FK, adapter_id, adapter_version, status (active|inactive|unknown), reason_code (ok|unreachable|rate_limited|unsupported|ambiguous|timeout|auth_error), response_summary_redacted JSONB, checked_at, duration_ms, evidence_id FK`
Idx: (finding_id, checked_at desc).

**remediation_actions** — `id, finding_id FK, action (revoke|rotate), provider_id, requested_by FK, requested_at, confirmed_at, status (requested|succeeded|failed|skipped), provider_response_redacted JSONB, replacement_ref NULL (pointer to secret store key, never the value), evidence_id FK`
**verification_results** — `id, remediation_action_id FK, kind (old_credential_dead|replacement_works), passed bool, reason_code, checked_at, evidence_id FK`

**evidence** (append-only) — `id bigserial, seq bigint unique, kind (scan_completed|finding_detected|validation|rotation|verification|nt_test|status_change|config_change|export), entity_type, entity_id, payload JSONB (redacted), actor_id NULL, prev_hash char(64), hash char(64), created_at`
`hash = SHA256(prev_hash || canonical_json(payload) || kind || entity_id || created_at)`. DB trigger rejects UPDATE/DELETE. A verifier job recomputes the chain (NT-4).

**alerts** — `id, type (active_credential|remediation_failed|verification_failed|scan_failed|history_not_searched|evidence_integrity|config_change), severity, finding_id NULL, scan_id NULL, message, status (open|acknowledged|resolved), created_at, acknowledged_by, resolved_at`
Idx: (status, severity).

**notification_channels / notifications** — `channel (email|webhook), target_enc, enabled, last_status, ...` and delivery log.

**audit_logs** — `id bigserial, seq, actor_id NULL, actor_role, action, entity_type, entity_id, ip, user_agent_hash, before JSONB NULL, after JSONB NULL (redacted), prev_hash, hash, created_at`
Append-only trigger like evidence. Idx: (created_at), (actor_id), (action).

**settings** — `key PK, value JSONB, is_secret bool, updated_by, updated_at`
Examples: `masking_policy`, `provider_allowlist_hosts`, `sandbox_accounts`, `scan_limits`, `retention_days`, `lockout_policy`, `risk_weights`.

**evaluation_fixtures / evaluation_runs / evaluation_results** — fixture manifest (`fixture_id, repo_id, ground_truth JSONB, partition (dev|ac3_reserved), created_at`), runs (`engine/config/version/seed/resource_envelope/started_at`), per-metric results with condition (`representative|boundary|failure`).

### 5.2 Key relationships
users→roles; repositories→scans→(findings via first/last seen); findings→finding_locations→commits; findings→validation_results; findings→remediation_actions→verification_results; evidence/audit referenced by FK ids; rules→secret_patterns.

## 6. API Design (REST, JSON, `/api/v1`)

Auth: `Authorization: Bearer <JWT>` or session cookie + CSRF header. Pagination: `?page=&page_size=` (max 100) returns `{items, page, page_size, total}`. Errors: RFC 7807. All mutating endpoints write audit entries. All responses are masked.

| Method | Path | Role | Description | PRD |
|--------|------|------|-------------|-----|
| POST | `/auth/login` | public | email+password → tokens/session | FR-001 |
| POST | `/auth/logout`, `/auth/refresh`, GET `/auth/me` | any | session management | FR-001 |
| GET/POST/PATCH | `/users` | platform_admin | user CRUD, global role assign | FR-002 |
| GET/POST/PATCH | `/teams`, `/teams/{id}` | platform_admin (write) / member (read own) | team CRUD, attach team admin | FR-047 |
| GET/POST/PATCH/DELETE | `/teams/{id}/members` | team_admin (own team) / platform_admin | membership and team roles | FR-049 |
| POST | `/repositories` | operator+ | register repo `{name, source_type, location, authorized_for_testing, provenance}` | FR-003 |
| GET | `/repositories`, `/repositories/{id}` | viewer+ | list/detail with coverage stats | FR-003 |
| PATCH/DELETE | `/repositories/{id}` | admin | update/archive | |
| POST | `/scans` | operator+ | `{repository_id, type, engines[], options}` → 202 + scan id | FR-005/006 |
| GET | `/scans`, `/scans/{id}` | viewer+ | status, progress, coverage (`history_covered`) | FR-010 |
| POST | `/scans/{id}/cancel` | operator+ | cancel | FR-010 |
| GET | `/scans/{id}/engine-comparison` | viewer+ | per-engine TP/FP/FN/time vs oracle | FR-008 |
| GET | `/findings` | viewer+ | filters: severity, validity, status, category, repo, branch, rule, engine, historical_only, q | FR-025 |
| GET | `/findings/{id}` | viewer+ | detail with locations, validity history, remediation, evidence refs | FR-026 |
| PATCH | `/findings/{id}/status` | operator+ | `{status, reason}` | FR-027 |
| POST | `/findings/{id}/validate` | operator+ | enqueue validity check | FR-011 |
| POST | `/findings/{id}/remediate` | operator+ | `{action, confirmation}` → rotate/revoke (sandbox only) | FR-029 |
| POST | `/findings/{id}/verify` | operator+ | independent re-test | FR-031 |
| GET | `/findings/{id}/evidence` | team members / auditor | evidence chain for this finding | FR-035 |
| POST | `/findings/{id}/reveal` | **team_admin of owning team only** | body `{reason, password}` → short-lived plaintext, `Cache-Control: no-store`; writes `reveal_events` + audit | FR-026 |
| POST | `/findings/{id}/remediation-requests`, `/…/{rid}/approve` | developer (request) / team_admin (approve) | approval flow | FR-050 |
| GET | `/teams/{id}/reveal-events` | team_admin / auditor | who revealed what and why | SEC-14 |
| GET/POST/PATCH | `/rules`, `/rules/{id}` | admin(write)/viewer(read) | list/create/new version/enable | FR-017 |
| POST | `/rules/test` | admin | run regex against sample text | FR-017 |
| GET/POST/DELETE | `/allowlists` | operator+ | manage | FR-018 |
| GET | `/alerts`, PATCH `/alerts/{id}` | viewer+/operator+ | list, acknowledge, resolve | FR-033 |
| GET | `/reports`, POST `/reports` | reviewer+ | list / generate (`type`, `format`) | FR-035/036 |
| GET | `/reports/{id}/download` | reviewer+ | file | |
| GET | `/evaluation/fixtures`, POST `/evaluation/runs`, GET `/evaluation/runs/{id}` | reviewer+/admin | run harness, metrics, NT results | FR-037 |
| GET | `/audit-logs` | admin/reviewer | filtered log | FR-040 |
| GET | `/audit-logs/verify` | admin/reviewer | verify hash chain | FR-039 |
| GET/PATCH | `/settings` | admin | settings (secrets write-only) | FR-041 |
| GET | `/health`, `/metrics` | internal | health/telemetry | FR-042 |

### Example
```http
POST /api/v1/scans
{ "repository_id": "…", "type": "history", "engines": ["native","gitleaks","trufflehog"],
  "options": { "all_branches": true, "max_file_size_kb": 1024 } }

202 Accepted
{ "id": "…", "status": "queued", "history_covered": false }
```
```http
PATCH /api/v1/findings/{id}/status
{ "status": "false_positive", "reason": "Documented test token in docs/example.md" }
```

## 7. Authentication and Authorization

- Password hashing Argon2id; min length 12; breach list check optional; lockout after 5 failures for 15 min (configurable); generic login errors.
- Access token 15 min; refresh token 7 days, rotating, stored hashed server-side; or server-side session with HttpOnly+Secure+SameSite cookie. CSRF token for cookie mode.
- **Team-scoped RBAC:** every request resolves `current_user → team memberships`. A dependency `require(permission, team_from=repo|finding|scan)` loads the owning team of the object and checks the user's team role (or global role). Deny by default. Repositories/services always add `WHERE team_id IN (user's teams)`; out-of-team objects return **404**.
- **Permission matrix**

| Action | team_viewer | developer | team_admin | auditor | platform_admin |
|--------|:--:|:--:|:--:|:--:|:--:|
| View team findings (masked) | ✔ | ✔ | ✔ | ✔ (all teams, read-only) | metadata only |
| View **entire** repo/finding information | – | – | ✔ | masked only | – |
| Run scan / validate | – | ✔ | ✔ | – | – |
| Mark false positive / accept risk | – | FP only | ✔ | – | – |
| Request remediation | – | ✔ | ✔ | – | – |
| Approve / execute rotate-revoke | – | – | ✔ | – | – |
| **Reveal secret (audited)** | – | – | ✔ | – | – |
| Manage team members | – | – | ✔ | – | ✔ |
| Create teams, providers, global settings | – | – | – | – | ✔ |
| View audit/reveal log | – | – | own team | ✔ | ✔ |

- Reveal and remediation are step-up actions: password re-entry + reason; both audited.
- Sensitive actions (rotate/revoke, reveal, role change, settings) require re-authentication or confirmation token **[Assumption]**.
- Rate limit login and mutation endpoints (Redis).

## 8. Detection Engine Design

### 8.1 Pipeline
`Input blob → Pre-filters → Candidate extraction → Context & entropy scoring → Allowlist → Fingerprint+mask → RawMatch`

1. **Pre-filters:** skip binaries and files > limit, but **do not skip** config/markup types that the base paper showed hold secrets (txt, toml, js, html, pem, yaml, json, env, ini, sh). Exclusions are explicit config, logged, and counted in coverage.
2. **Provider-specific rules:** anchored regexes with checksum/format validation where possible (e.g., AWS access key IDs `AKIA…`, GitHub token prefixes, Stripe `sk_live_` etc.). Avoid generic suffix-only patterns such as `.*(key|token)$` (base paper: major FP/FN cause).
3. **Contextual keyword rules:** assignment context (`api_key =`, `"password":`) within N characters; key-name on either side; handles quoted/unquoted and multi-line (private-key PEM blocks must contain actual base64 body, not just `-----BEGIN … KEY-----` template).
4. **Entropy heuristic:** Shannon entropy per charset (base64/hex) with length bounds; entropy alone yields only **low-confidence** candidates. Known non-secret shapes (Git commit SHAs, UUIDs, hashes in lock files, placeholders like `changeme`, `xxxx`, `sk_live_1111…`, `example.com` credentials) are downweighted.
5. **Allowlists:** by fingerprint, path glob, rule, regex; recorded as suppressions (not deletions) so the evaluation can count them.
6. **Confidence:** 0–1 from rule base confidence + context bonus + entropy fit − placeholder penalty.
7. **Fingerprint:** `HMAC-SHA256(server_key, normalized_secret)`; stable across commits/files; used for dedup.
8. **Mask:** per policy; default first 4 + last 2 chars for tokens ≥ 20 chars, otherwise fingerprint only; private keys show only header type + fingerprint.

### 8.2 Engines
- `NativeEngine` — implements 8.1; the SecureScan contribution baseline.
- `GitleaksEngine` — runs `gitleaks detect --no-banner --report-format json --source <repo>` (version pinned) and normalizes output; secrets redacted at source where possible (`--redact` if the validator can obtain the value another way; otherwise read in memory and discard).
- `TruffleHogEngine` — `trufflehog git file://<repo> --json` (`--no-verification` by default; **verification is done by our own Credential Verifier** to keep the O3 subsystem separately testable and avoid uncontrolled network calls).
- Engines emit `RawMatch{engine, rule_key, file_path, line, commit_sha, secret_value(handle), context}`.
- `EngineRegistry` selects engines by name; the comparison view runs engines on the same fixtures with the same envelope (AC-4).

### 8.3 Finding Normalizer
Maps engine-specific rule IDs to `secret_patterns`; dedups by fingerprint; merges locations across engines; sets `engines[]`; classifies category; computes `in_head` / `in_history`; stores `masked_preview`; discards raw value unless validation is queued (then the value lives only in the worker's memory or a short-TTL encrypted blob, see §15).

## 9. Git History Scanning Workflow

```mermaid
sequenceDiagram
  participant UI
  participant API
  participant Q as Queue
  participant W as Scan Worker
  participant G as Git workspace
  participant E as Engines
  participant DB
  UI->>API: POST /scans {type: history}
  API->>DB: create scan(status=queued) + audit
  API->>Q: enqueue scan_task
  Q->>W: scan_task
  W->>G: clone/fetch --mirror (hooks disabled, read-only)
  W->>G: list refs; rev-list --all (all branches/tags)
  loop each commit (topological), each changed blob
    W->>G: git show / diff-tree (added lines + full blob at HEAD)
    W->>E: scan_blob(text, ctx)
    E-->>W: RawMatch[]
  end
  W->>DB: upsert commits, findings, locations (masked)
  W->>W: coverage check: processed == reachable?
  W->>DB: scan.status=completed, history_covered=true/false
  W->>DB: append evidence(scan_completed)
  alt coverage incomplete
    W->>DB: status=degraded + alert(history_not_searched)
  end
```
Details:
- **Branches/tags:** all refs from `git for-each-ref`; each commit records which refs contain it (`git branch -a --contains` batch or reachability map).
- **History strategy:** for each commit, scan **added lines** from `git diff-tree -p -m --first-parent`-aware diffs (merge commits handled explicitly) plus full-blob scan for initial commits and when a file is added. Optionally full-tree scan at selected commits for the oracle comparison.
- **Deleted-from-HEAD detection:** after collecting findings, check whether the value (by fingerprint) appears in HEAD blobs: `in_head`. `historical_only = in_history AND NOT in_head`.
- **Deleted/force-pushed objects:** unreachable objects (`git fsck --lost-found`, reflog) scanned as optional "dangling" mode (Could-have).
- **Large repos:** streaming `git cat-file --batch`; per-file size/time limits; chunked commit batches with checkpoints so a scan can resume.
- **Safety:** clone with `-c core.hooksPath=/dev/null`, `--no-checkout` where possible, `protocol.file.allow` limited, workspace per scan, deleted after retention.
- **Coverage guard (NT-2):** the system only displays "no findings" with a coverage statement; `history_covered=false` renders as "History not fully searched."

### 9.1 Current-tree scan (O1)
Checkout/read blobs at HEAD (or specified ref), run engines on all included files, mark findings `in_head = true`.

### 9.2 Pull requests (Could-have / MOCK)
`type=diff` with `base_ref` and `head_ref` local branches: scan only the diff. Hosted PR webhooks are FUTURE.

### 9.3 Configuration files / environment variables
- Files: handled by tree and history scans (`.env`, `*.yaml`, `*.toml`, `*.json`, `*.ini`, `docker-compose*`, CI workflow files, IaC such as Terraform).
- Environment variables: parsed from `.env`-style files and `Dockerfile ENV/ARG`, compose `environment:`, CI `env:` blocks with key-name heuristics. Live process environment is **not** inspected (FUTURE).

## 10. Live-System Workflow

"Live system" = the service a credential authenticates to (primary, charter) and optionally a supplied config snapshot/test endpoint (secondary).

```mermaid
flowchart TD
  F[Normalized finding] --> M{Provider adapter supports?}
  M -- no --> U1[Unknown: unsupported]
  M -- yes --> C{Target authorized?<br/>host on allowlist,<br/>sandbox account}
  C -- no --> U2[Unknown: not authorized<br/>no network call]
  C -- yes --> R[Rate limiter + timeout + circuit breaker]
  R --> V[Least-invasive read-only call]
  V --> X{Response}
  X -- accepted --> A[Active]
  X -- rejected/revoked --> I[Inactive]
  X -- timeout/5xx/429/ambiguous --> U3[Unknown + reason]
  A & I & U1 & U2 & U3 --> S[(validation_results + evidence)]
  S --> RS[Update validity_status, recompute risk]
```
Rules:
- `Inactive` only on an explicit provider rejection that the adapter is certain about (e.g., 401 "bad credentials"). Everything else is `Unknown`.
- A credential **must never** be used for anything beyond identity/"whoami"-class read calls.
- Raw secret passed to adapter via `SecretHandle`; result redacted.
- Network egress from workers restricted to `provider_allowlist_hosts` via an egress proxy/firewall; DNS and redirects checked.
- The O3 subsystem (`validation` module) can be invoked standalone by CLI: `python -m app.cli validate --fixture <id>`.

### 10.1 Live config snapshot scan (MOCK)
`POST /scans {type: config_snapshot, snapshot_upload_id}` → engines scan the uploaded text/zip. Fetching arbitrary URLs is disabled unless the host is allowlisted.

## 11. Remediation and Verification Workflow (O4)

```mermaid
sequenceDiagram
  participant Op as Operator
  participant API
  participant Rem as Remediation Orchestrator
  participant P as Provider (sandbox)
  participant Ver as Independent Verifier
  participant Ev as Evidence
  Op->>API: POST /findings/{id}/remediate {action, confirmation}
  API->>API: checks: role, finding Active, repo authorized, account in sandbox allowlist
  API->>Rem: enqueue
  Rem->>P: revoke OR create-new + revoke-old
  P-->>Rem: response (redacted)
  Rem->>Ev: append rotation evidence
  Rem->>Ver: schedule verification (delay/backoff)
  Ver->>P: re-test ORIGINAL credential (different call path)
  P-->>Ver: rejected / still accepted / error
  alt rejected
    Ver->>Ev: verification_passed
    Ver->>API: finding.remediation_verified=true, status=remediated_verified
  else still accepted
    Ver->>Ev: verification_failed
    Ver->>API: status=open, alert(verification_failed)
  else error
    Ver->>Ev: verification_inconclusive
    Ver->>API: stays open, retry then alert
  end
```
- Rotation API "200 OK" never marks success (research paper §IV.E).
- Replacement credentials are written to the configured secret store/env target; never returned by API or logged.
- Failed remediation leaves the finding open (fail-safe).
- Source cleanup (history rewrite) is out of scope; the UI explains that revocation, not deletion, removes the risk.

## 12. Risk Scoring Logic

`risk_score (0–100) = clamp( 100 × Σ(wᵢ·fᵢ) )` with default weights (editable in `settings.risk_weights`, versioned):

| Factor | Weight | Values |
|--------|--------|--------|
| Validity (f_validity) | 0.40 | active=1.0, unknown=0.55, not_checked=0.45, inactive=0.10 |
| Secret type sensitivity (f_type) | 0.20 | private_key/cloud root=1.0, api_key_secret/auth_token=0.8, db_url=0.7, password=0.6, generic=0.4, username=0.2, other=0.1 |
| Detection confidence (f_conf) | 0.15 | confidence 0–1 |
| Exposure (f_exposure) | 0.15 | in_head & public=1.0; in_head private=0.7; historical_only & public=0.8; historical_only private=0.5 |
| Corroboration (f_corr) | 0.10 | 1 engine=0.4; 2 engines=0.8; ≥3 or verified=1.0 |

Severity mapping: **Critical ≥ 80**, **High 60–79**, **Medium 40–59**, **Low 20–39**, **Info < 20**.
Overrides: `validity=active` ⇒ severity at least **High**; `validity=active AND secret_type in (private_key, cloud admin)` ⇒ **Critical**; `false_positive` ⇒ excluded from counts but retained; `remediation_verified` ⇒ severity set to Info and score frozen with note. `unknown` never lowers below Medium when confidence ≥ 0.7. `risk_breakdown` JSON stores the factor values so the UI can explain the score.

## 13. Notification / Alerting Flow

1. Domain events (`finding.active_detected`, `remediation.verification_failed`, `scan.degraded`, `scan.history_not_covered`, `evidence.integrity_failed`, `config.changed`) are emitted by services.
2. `AlertService` creates an alert (dedup window per entity/type) and writes audit/evidence.
3. `Notifier` worker fans out to channels per severity policy: in-app (always), email/webhook (≥ High). Payload: type, severity, finding id, link, masked preview, no secrets.
4. Delivery attempts are logged with retry/backoff (3 tries); failures create a low-severity system alert.
UI polls `/alerts?status=open` (or SSE) and updates the bell badge.

## 14. Background Jobs / Queue Design

| Queue | Tasks | Notes |
|-------|-------|-------|
| `scan` | `run_scan(scan_id)`, `engine_compare(scan_id)` | concurrency limited; per-repo lock; checkpoint/resume; soft time limit |
| `validate` | `validate_finding(finding_id)`, `validate_batch` | per-provider rate limiter (token bucket in Redis); circuit breaker |
| `remediate` | `execute_remediation(action_id)`, `verify_remediation(action_id)` | single concurrency per credential; delayed verification with backoff |
| `notify` | `send_notification` | retry |
| `maintenance` | `verify_evidence_chain`, `cleanup_workspaces`, `retention_purge`, `config_drift_check` (NT-5) | scheduled (Celery beat) |
| `eval` | `run_evaluation(run_id)` | isolated, uses frozen envelope |

Task rules: idempotent; acks-late; retries with exponential backoff and jitter; dead-letter table for permanently failed tasks with alert; task payloads contain IDs only (never secrets).

## 15. Secret Handling Inside the System

- **Default:** the database stores only fingerprint + masked preview + location. The raw value exists only as `SecretHandle` in worker memory while needed for fingerprinting/masking, validation, or rotation.
- **Old (leaked) credential — verification after a delay and reveal:** the value is **re-read from the Git object** (`commit + path + line`) at the moment it is needed. Nothing is decrypted from the database. Fallback only if the Git object is no longer available: a short-TTL encrypted `secret_vault` entry.
- **Replacement credential (after rotation):** encrypted with the owning team's DEK (AES-256-GCM; DEK wrapped by the master key from env/secret manager) and written to `secret_vault`, or delivered straight to the team's configured sandbox `secret_target`. It is viewable **once** by the team admin, then purged (also purged at TTL, default 24 h). Afterwards only the fingerprint remains.
- **Decryption:** only inside the API/worker process that holds the master key; plaintext is returned only by the reveal endpoint over TLS with `Cache-Control: no-store`, never written to logs, jobs, caches or metrics.

### 15.1 Reveal flow (team admin only)

```mermaid
sequenceDiagram
  participant TA as Team Admin
  participant API
  participant Z as Authz (team + role)
  participant S as Source (Git object / vault)
  participant A as Audit + reveal_events
  participant N as Notifier
  TA->>API: POST /findings/{id}/reveal {reason, password}
  API->>Z: owning team? role == team_admin? reveal_enabled? rate limit?
  Z-->>API: allow / deny (deny is audited too)
  API->>API: step-up: verify password
  API->>S: re-read value (git cat-file) or decrypt vault entry
  S-->>API: plaintext (memory only)
  API->>A: append reveal_events + audit (who, when, why, team, finding, source, IP)
  API->>N: notify other team admins + auditor
  API-->>TA: plaintext for 30 s (no-store)
```
Denied or failed attempts are logged as well. Limits (default): 10 reveals per admin per hour; reason ≥ 10 characters; auto-hide after 30 s in the UI.
- Never in: logs, evidence payloads, audit payloads, API responses, error messages, job payloads, metrics labels, Sentry-style telemetry.
- Log filters redact patterns matching loaded rules; unit test asserts no secret leaks in log output (AC-P3).

## 16. Logging, Monitoring, Audit Trail

- **App logs:** structured JSON (timestamp, level, correlation_id, user_id, route, duration). Redaction filter on all handlers.
- **Audit log:** user-visible, hash-chained, covers who/what/when/before/after (redacted).
- **Evidence store:** machine facts about detection/validation/remediation/verification, hash-chained, with periodic anchor (daily chain-head hash exported to a file/report) so deletion of the tail is detectable.
- **Metrics (Prometheus):** scan duration, commits/sec, findings by severity/validity, provider error rate, Unknown rate, queue depth, verification pass rate, evidence-chain status.
- **Health:** `/health/live`, `/health/ready` (DB, Redis, workspace volume, engines present with expected versions).
- **Alerts on ops:** queue stuck, worker down, chain integrity failure.

## 17. Error Handling Strategy

- **API errors:** RFC 7807 `{type, title, status, detail, code, correlation_id}`; 400 validation, 401, 403, 404, 409 conflict (e.g., scan already running), 422, 429, 5xx generic. No stack traces or secrets.
- **Domain exceptions:** `NotAuthorizedTarget`, `ProviderUnavailable`, `ScanIncomplete`, `EvidenceIntegrityError` → mapped to codes and alert rules.
- **Worker failures:** retry (transient), mark `failed`/`degraded` (permanent) while retaining partial results and last valid state; never mark success on partial coverage.
- **Fail-secure defaults:** unknown/unreachable ⇒ `Unknown`; failed remediation ⇒ open; verification error ⇒ unverified; unauthorized target ⇒ no outbound call.
- **UI:** error boundary per route; typed error mapping to Design-System error states with correlation ID.
- **Negative-test mapping:** NT-1 → `deleted_not_remediated` rule; NT-2 → `history_covered` guard; NT-3 → active-left-valid alert; NT-4 → chain verification; NT-5 → config-drift detection triggering re-validation.

## 18. Security Architecture

- **Trust boundaries:** (1) browser ↔ API; (2) API ↔ worker/queue; (3) worker ↔ untrusted repository content; (4) worker ↔ external providers (egress allowlist); (5) app ↔ DB/evidence (append-only).
- **Untrusted repo handling:** sandboxed workspace volume (non-root container, read-only root FS, no network except Git remote if cloning; engines run with CPU/memory/time limits); no execution of repo code; Git hooks disabled; symlink and path traversal checks; regex timeouts (re2 where possible) against ReDoS.
- **Web security:** HTTPS/TLS; HSTS; CSP; secure cookies; CSRF; CORS allowlist; input validation (Pydantic/zod); output encoding; rate limiting; dependency scanning (pip-audit, npm audit); SBOM.
- **Secrets for the app:** env vars / Docker secrets; startup validation; `.env.example` only (no real values).
- **Least privilege:** DB roles (app role cannot UPDATE/DELETE evidence/audit tables); provider sandbox tokens with minimum scopes; per-adapter credentials in the secret store.
- **Authorization for dangerous actions:** repository `authorized_for_testing`, provider sandbox allowlist, explicit confirmation, audit.
- **Threat model (summary, to be expanded for D1):** leaked secret via our logs/UI; malicious repo content; SSRF through adapter URLs; provider abuse/rate limits; privilege escalation; evidence tampering; replay of remediation requests; dependency compromise.

## 19. Deployment Architecture

```mermaid
flowchart TB
  subgraph Host[Lab server / Docker host]
    NG[Nginx / Caddy reverse proxy - TLS]
    FE[frontend container]
    API[api container]
    WK[worker container x N]
    BEAT[beat scheduler]
    PGc[(postgres)]
    RDc[(redis)]
    VOL[(workspace volume)]
    EG[egress proxy - allowlist]
    MH[MailHog dev]
  end
  NG --> FE
  NG --> API
  API --> PGc
  API --> RDc
  WK --> RDc
  WK --> PGc
  WK --> VOL
  WK --> EG --> PROV[Provider sandbox / mock]
```
- `docker-compose.yml` for local/lab; one-command bring-up (`make up`); migrations on start (`alembic upgrade head`); seed roles and an admin from env.
- Environments: `dev`, `lab` (evaluation, frozen versions), optional `demo`. Evaluation runs use the `lab` profile with pinned image digests and tool versions (AC-4).
- Backups: nightly `pg_dump` + evidence anchor file; restore procedure documented (recovery evidence).

## 20. Scalability Considerations

- Stateless API containers scale horizontally; workers scale per queue.
- Large repositories: streaming Git reads, batch commits (e.g., 500), checkpoints, per-file limits; parallel blob scanning with a process pool; incremental scans (`--since <sha>`) for subsequent runs.
- DB: indexes in §5; partition `evidence`/`audit_logs` by month if > 10M rows; keyset pagination for findings.
- Provider calls: token buckets and caches (validity cache TTL short and visible as `checked_at`).
- Targets (assumption): 1 repo × 100k commits per hour per worker on the frozen envelope; to be measured and reported, not assumed.

## 21. Testing Strategy

| Level | Content |
|-------|---------|
| Unit | Rules (positive/negative samples), entropy, masking, fingerprinting, risk scoring, adapter logic with recorded/mock responses, RBAC, hash chain |
| Integration | API + DB + Redis; scan on fixture repos; engine wrappers; remediation/verification with mock provider (all states) |
| System/E2E | Playwright: login → connect repo → scan → see historical-only Active finding → rotate in sandbox → verified → export evidence |
| Security | Secret-leak test (grep logs/API/reports for planted secrets), authz tests per route, SSRF/path-traversal tests, dependency audit, ReDoS tests |
| Evaluation (acceptance) | Fixture corpus with ground truth: representative, boundary (e.g., secret split across commits, renamed files, deleted then re-added, rebased/force-pushed, binary-adjacent, large files, test/dummy keys), failure (provider down, rate-limited, unsupported, ambiguous, scan interrupted). Metrics: precision, recall, F1, historical recall, validation accuracy, verified invalidation rate, Unknown rate, latency. AC-3 partition reserved; negative tests NT-1…NT-5 automated |
| Accessibility | axe-core in CI, keyboard walkthrough of key flows |
| Reproducibility | CI job rebuilds from clean checkout, pinned versions, scripted runbook |

Quality gates: coverage thresholds (e.g., ≥ 80% on `engine`, `validation`, `remediation`), lint/type checks (ruff, mypy, eslint, tsc), no secrets in repo (self-scan).

## 22. Mapping Requirement → Component

| PRD | Component |
|-----|-----------|
| FR-001/002 | `auth`, RBAC dependencies |
| FR-003/004 | `repositories` service |
| FR-005…FR-010 | `scans`, `engine`, workers |
| FR-011…FR-015 | `validation`, `providers` |
| FR-016…FR-021 | `engine`, `rules`, normalizer |
| FR-022/023 | `risk` service |
| FR-024…FR-028 | `findings`, frontend features |
| FR-029…FR-032 | `remediation`, verifier, `evidence` |
| FR-033/034 | `alerts`, notifier |
| FR-035/036 | `reports`, `evaluation` |
| FR-037/038 | `evaluation` harness |
| FR-039/040 | `audit` |
| FR-041/042 | `settings`, health/metrics |

## 23. Open Technical Decisions (record as ADRs)

1. Which two O2 reference approaches are compared (default: Gitleaks vs TruffleHog; SecureScan-native as the candidate/baseline).
2. Which real sandbox provider(s) (e.g., GitHub PAT via a throwaway account/org; AWS IAM test user in a sandbox account).
3. Session vs JWT.
4. Where replacement credentials are stored after rotation.
5. Whether the raw-secret vault (short TTL) is acceptable under the project's security review, versus re-extracting the value from Git at verification time (preferred if feasible: re-read the blob by commit+path+line instead of storing).
