# PRD.md — CYBER-137 Project Requirement Document

**Project title:** CYBER-137 — Detecting Secrets Across Version Control History and Live Systems
**Working product name:** SecureScan (from the project research paper)
**Document status:** Draft v0.1 — for team review before CP1 Gate 1
**Source-of-truth order:** (1) CYBER-137 charter PDF → (2) SecureScan research paper (the paper being improved) → (3) Basak et al. base paper (arXiv:2307.00714)

> Where this PRD adds detail the sources do not state, it is tagged **[Assumption]**. Anything the sources leave open is in §14 (Open Questions). Charter requirement IDs (FR-1…FR-7, NFR-1…NFR-6, AC-1…AC-4, KPI-1…KPI-6, NT-1…NT-5, O2…O5, D1…D7) are preserved in the "Charter ref" fields so the work can be traced back to the approved specification.

---

## 1. Project Summary

CYBER-137 is a web-based, evidence-oriented system that treats secret leakage as a **credential lifecycle problem**, not a source-code editing problem. It runs four explicit stages:

**Detect → Validate → Rotate/Revoke → Verify**

1. **Detect** secrets in the current working tree *and* in previous Git commits (reference contribution, charter O2).
2. **Validate** whether each detected credential is still live — `Active`, `Inactive`, or `Unknown` (differentiating contribution, charter O3).
3. **Rotate/Revoke** confirmed exposures, in isolated researcher-owned test accounts only.
4. **Verify** independently that the old credential no longer works (integrated result, charter O4), and record an evidence chain that supports independent acceptance (O5).

The web application is the operator interface and orchestration layer around this pipeline. Per the charter, a dashboard on its own does **not** count as completion; the complete workflow must be demonstrable (charter FR-6).

## 2. Problem Statement

Credentials committed to version control remain in Git history after they are deleted from current files. The common fix — delete the secret and commit — leaves it retrievable by anyone who clones the repository, and it does not prove the underlying credential was disabled. The consequence is an avoidable confidentiality, integrity, availability or authorisation failure.

Evidence from the base paper (Basak et al.) that motivates the design:
- No evaluated tool achieved both high precision and high recall (GitHub Secret Scanner precision 75% / recall ≈ 6%; Gitleaks recall 88% / precision 46%; most others under 7% precision).
- False positives come from generic regex and ineffective entropy calculation; false negatives from faulty regex, skipped file types, and insufficient rulesets.
- Different tools find different true secrets (low overlap), so relying on one detector is risky.
- Verification against provider APIs raised TruffleHog precision from ~6% to ~90% (at the cost of missing unverifiable secrets).
- Remediation in existing tools is a manual workflow; none prove that a credential was actually invalidated.

## 3. Objectives

| ID | Objective | Charter ref |
|----|-----------|-------------|
| OBJ-1 | Detect secrets in current source and configuration (CP1 baseline). | O1 |
| OBJ-2 | Reproduce a reference: search Git history for previously-committed secrets, comparing at least two feasible approaches via a documented trade-off. | O2 |
| OBJ-3 | Determine whether detected credentials remain valid, as a separately testable subsystem. | O3 |
| OBJ-4 | Verify rotation rather than removal for exposed credentials; demonstrate the complete workflow. | O4 |
| OBJ-5 | Validate detection accuracy and rotation completeness independently under representative, boundary and failure conditions. | O5 |

## 4. Scope

### 4.1 In scope (this version)
- Operator web UI (login, role-based access, dashboards, finding detail, reports).
- Repository connection by **local path / clone URL** of researcher-controlled repositories.
- Working-tree **and** full-history scanning, all branches.
- Two or more detection engines behind one interface (e.g., Gitleaks-based reference, TruffleHog-based reference, SecureScan native rules) so they can be compared (charter O2 requirement).
- Finding normalization with **fingerprints** (never raw secrets in logs or DB by default).
- Provider adapters for validity checks (Active / Inactive / Unknown) against **sandbox/test accounts and a mock provider**.
- Rotation/revocation orchestration against sandbox accounts and the mock provider.
- Post-remediation independent verification and an append-only evidence record.
- Evaluation harness: ground-truth fixtures, metrics (precision, recall, F1, historical recall, validation accuracy, verified invalidation rate, latency), negative tests NT-1…NT-5.
- Rule/pattern management, allowlists, false-positive review, alerts, reports/export, audit log, admin settings.

### 4.2 Out of scope (explicitly excluded by charter or not required)
- Notebook-only, model-only, single-function, dashboard-only, or unvalidated library-integration demos (charter exclusion).
- Production certification, universal generalisation, unattended high-stakes operation outside the validated envelope (charter exclusion).
- Uncontrolled offensive testing; use of real third-party credentials; testing against accounts the team does not own.
- Automated Git history rewriting/sanitization (BFG / git-filter-repo) — future work in the research paper.
- OCR scanning of images/PDFs, full ML classification — future work.

## 5. Target Users and Personas

Stakeholder ownership is **not confirmed** in the charter ("KL deployment stakeholder and operational decision owner must be confirmed before approval"). Personas below are working assumptions.

| Persona | Role | Goals | Pain points |
|---------|------|-------|-------------|
| **Asha — Security Operator** (primary; charter: "system operators and reliability engineers") | Triage and remediate leaked credentials | See which leaks are still live; prove they were rotated | Alert fatigue; can't tell deleted vs. dead secrets |
| **Ravi — Reliability/DevOps Engineer** | Owns repos/services where secrets leak | Fast actionable findings; clear remediation steps | False positives; unclear what to rotate first |
| **Dr. Meera — Independent Reviewer / Evaluator** (charter O5, AC-3) | Independently checks acceptance | Reproduce results; inspect immutable evidence | Unverifiable claims; mutable logs |
| **Meena — Team Admin (project manager)** | Manages one project team and its repositories | See everything about her team's repos; approve and execute remediation; control who in the team sees what | Needs accountability without exposing other teams' data |
| **Dev — Developer (team member)** | Commits code in the team's repo | See own team's findings (masked), request fixes, mark false positives | Does not need or get raw secrets |
| **Platform Admin** | Runs the system for the organisation | Create teams, assign team admins, configure providers and limits | Must not become a way around team isolation |

**Access model (team-scoped RBAC) — decided with the project owner:**
- A **team** is a corporate-style project team. Each team owns its project(s) and its own repository(ies); developers on the team collaborate in them.
- **Every repository belongs to exactly one team.** Findings, scans, alerts, reports and evidence inherit that team. Users only see data of teams they belong to.
- **Global roles:** `platform_admin` (creates teams, assigns team admins, configures providers/limits; sees team metadata and audit, **cannot reveal secrets**), `auditor` (independent reviewer/evaluator: read-only, masked, across teams, plus evidence/evaluation/audit), `user` (default; all data access comes from team membership).
- **Team roles (per team membership):** `team_admin` (manager: sees the **entire** information of the team's repositories, approves/executes remediation, can reveal secrets under audited controls, manages team members), `developer` (views team findings masked, runs scans/validation, requests remediation, marks false positives with reason), `team_viewer` (read-only, masked).
- A user can belong to several teams with different roles.

## 6. User Stories

- US-01: As an operator, I connect a test repository so it can be scanned without exposing its contents unnecessarily.
- US-02: As an operator, I run a scan over all branches and full commit history and see a secret that exists only in an old commit.
- US-03: As an operator, I see for each finding whether the credential is Active, Inactive, or Unknown, and why.
- US-04: As an operator, I trigger rotation/revocation for a confirmed Active credential in a sandbox account and see the provider response (redacted).
- US-05: As a reviewer, I see an independent re-test proving the old credential no longer works, in an evidence chain I can export.
- US-06: As an operator, I mark a finding as false positive or allowlisted test value with a reason; the decision is audited.
- US-07: As an admin, I add or tune a detection rule and test it against fixtures before enabling.
- US-08: As an evaluator, I run the acceptance harness (AC-1…AC-4, negative tests NT-1…NT-5) and export a metrics report.
- US-09: As an operator, I get an alert when an Active credential is found or when remediation verification fails.
- US-10: As an admin, I review the audit log to reconstruct who did what.

## 7. Functional Requirements

Priority uses MoSCoW. "Charter ref" ties to charter IDs.

### Module A — Authentication and Role-Based Access

**FR-001: The system shall authenticate users with email/password and issue short-lived sessions or JWTs.**
Priority: Must-have | Charter ref: NFR-3
Description: Passwords hashed (Argon2id/bcrypt); lockout/throttling on repeated failures.
Acceptance Criteria:
- Valid credentials produce a session; invalid credentials return a generic error.
- After N failed attempts (configurable) the account is temporarily locked and the event is audited.

**FR-002: The system shall enforce team-scoped role-based access (global roles + team roles, see §5) on every API route and UI page.**
Priority: Must-have | Charter ref: NFR-3 (least privilege)
Acceptance Criteria:
- A `team_viewer` cannot trigger scans, rotation, or rule changes (HTTP 403).
- Only `platform_admin` can manage teams, providers, and global settings.
- Authorization is checked server-side, not only hidden in the UI.

### Module A2 — Teams and Team-Scoped Access

**FR-047: The system shall let a platform admin create teams, assign team admins, and attach repositories to exactly one team.**
Priority: Must-have
Acceptance Criteria:
- A repository cannot be created without a `team_id`.
- Moving a repository to another team is an audited platform-admin action.

**FR-048: The system shall restrict all team data (repositories, scans, findings, alerts, reports, evidence) to members of that team, plus auditors (masked, read-only).**
Priority: Must-have
Acceptance Criteria:
- A user in Team A requesting a Team B finding gets HTTP 404 (not 403, to avoid leaking existence).
- List endpoints, search, dashboards, exports and counts include only the user's teams.
- Automated cross-team isolation tests cover every endpoint.

**FR-049: A team admin shall be able to view the entire information of their team's repositories and findings and manage team membership and team roles.**
Priority: Must-have
Acceptance Criteria:
- Team admin sees all locations, commit context, validity history, remediation and evidence for the team's findings.
- Team admin can add/remove members and set `developer`/`team_viewer`/`team_admin` roles; each change is audited.
- A team must always keep at least one team admin.

**FR-050: The system shall support a remediation approval step: developers request rotation/revocation; a team admin approves and executes it.**
Priority: Should-have
Acceptance Criteria:
- Request, approval and execution are separate audited events by different users where the team has more than one member **[Assumption]**.

### Module B — Repository Connection

**FR-003: The system shall allow an authorized user to register a repository by local path or clone URL.**
Priority: Must-have | Charter ref: FR-1
Description: Repositories are researcher-controlled test repos. Any access token used for cloning is stored encrypted and never shown.
Acceptance Criteria:
- Registration validates path/URL, records provenance (source, access date, owner, licence/permission note) per charter evidence manifest.
- Invalid or unreachable repos produce a clear, non-leaky error.
- A repo can be flagged `authorized_for_testing = true`; scans and remediation are blocked otherwise.

**FR-004: The system shall validate repository provenance and quality gates before use.**
Priority: Should-have | Charter ref: FR-1
Acceptance Criteria:
- Records commit count, branch list, default branch, size, HEAD SHA, and fixture manifest ID.
- Rejects repos missing an authorization flag.

### Module C — Current-State and Commit-History Scanning

**FR-005: The system shall scan the current working tree of a repository for secrets.**
Priority: Must-have | Charter ref: O1, FR-5
Acceptance Criteria:
- Detects planted secrets in source, config, `.env`-style, YAML/JSON/TOML/HTML files.
- Does not skip file types that the base paper showed contain secrets (txt, toml, js, html, pem).

**FR-006: The system shall scan all commits on all branches and report the commit, file path, and line of each finding.**
Priority: Must-have | Charter ref: O2, FR-2
Description: Includes secrets that were deleted from HEAD but remain in history ("historical-only" findings).
Acceptance Criteria:
- A secret added in commit A and removed in commit B is reported with `introduced_in = A`, `present_in_head = false`.
- Each finding has `commit_sha`, `branch(es)`, `file_path`, `line_start`, `author`, `commit_date`.
- Findings are de-duplicated by fingerprint while retaining every location.

**FR-007: The system shall provide a one-command reproducible reference scan path with an independent expected-result oracle.**
Priority: Must-have | Charter ref: FR-2, D2
Acceptance Criteria:
- A CLI/script scans a fixture repo and compares results to `expected_findings.json` produced independently of the scanner.
- Output includes TP/FP/FN and historical recall.

**FR-008: The system shall support at least two interchangeable detection approaches for the O2 reference and record a documented comparison.**
Priority: Must-have | Charter ref: CP1 Gate 2
Acceptance Criteria:
- Engines run through the same `DetectionEngine` interface on the same fixtures and resource envelope.
- A comparison report lists precision, recall, F1, scan time, and alert count per engine.

**FR-009: The system shall scan pull-request diffs.**
Priority: Could-have
Description: Diff-only scan of PR head vs. base; requires provider integration.
Acceptance Criteria:
- Given a local branch pair, the system scans only the diff and reports findings.

**FR-010: The system shall run scans asynchronously with progress, cancellation, and resumability.**
Priority: Must-have | Charter ref: NFR-6
Acceptance Criteria:
- Scan status: `queued`, `running`, `completed`, `failed`, `cancelled`, `degraded`.
- A failed scan keeps partial results and does not claim "history searched" unless it completed (guards NT-2).

### Module D — Live-System Scanning and Credential Validation

> The charter's primary evidence is "repositories with secrets in history **and live credential validation endpoints**." In this PRD, "live system" primarily means the *live service that the credential authenticates to*. Scanning arbitrary live endpoints/cloud storage for secrets is a separate, lower-priority capability.

**FR-011: The system shall determine, for each supported finding, whether the credential is Active, Inactive, or Unknown.**
Priority: Must-have | Charter ref: O3, FR-3, KPI-2
Acceptance Criteria:
- Provider adapter maps a finding to a provider; uses the least-privileged, read-only/minimally-invasive endpoint.
- `Unknown` is returned when the service is unreachable, rate-limited, unsupported, or ambiguous; it is never silently treated as Inactive.
- Result stores `status`, `checked_at`, `adapter`, `evidence_ref`, and a redacted response summary.

**FR-012: The validity subsystem shall be separately testable, with versioned configuration and evidence.**
Priority: Must-have | Charter ref: FR-3, D3
Acceptance Criteria:
- Can be run standalone against a list of fingerprints/fixtures.
- Adapter config and version are stored with every validity result.

**FR-013: The system shall provide a provider adapter framework with at least one mock provider and one real sandbox provider.**
Priority: Must-have
Acceptance Criteria:
- Adapter interface: `supports(finding)`, `validate(credential)`, `rotate(credential)`, `verify(credential)`.
- Mock provider can simulate Active, Inactive, rate-limited, timeout, ambiguous responses.
- **[Assumption]** Real sandbox provider(s) to be chosen from researcher-owned accounts (see Open Question OQ-4).

**FR-014: The system shall enforce rate limits, timeouts, and retry/backoff on all provider calls and respect provider terms.**
Priority: Must-have | Charter ref: NFR-3
Acceptance Criteria:
- Calls to non-allowlisted hosts are blocked.
- Rate-limit responses produce `Unknown`, with retry scheduled.

**FR-015: The system shall optionally scan live configuration artifacts (e.g., supplied env/config snapshots or a test endpoint response) for secrets.**
Priority: Could-have
Acceptance Criteria:
- Accepts uploaded config/env snapshot or a registered test endpoint URL and runs the same detection pipeline.
- Out-of-allowlist endpoints are refused.

### Module E — Secret Detection Engine and Rule Management

**FR-016: The detection engine shall combine provider-specific regex rules, contextual keywords, entropy heuristics, and allowlists.**
Priority: Must-have | Charter ref: FR-5
Acceptance Criteria:
- Each finding stores `rule_id`, `secret_type`, `confidence`, and detection method.
- Entropy checks are not the sole trigger for high-confidence findings (base paper: ineffective entropy → false positives).

**FR-017: The system shall provide a rule/pattern management UI and API with versioning.**
Priority: Must-have
Acceptance Criteria:
- Create/edit/enable/disable rules; every change creates a new rule version and an audit entry.
- A rule must pass a test panel (positive and negative samples) before it can be enabled.

**FR-018: The system shall support allowlists/ignore rules for known test values (path, fingerprint, rule).**
Priority: Must-have
Acceptance Criteria:
- Allowlist entries require a reason and owner; are audited; can expire.

**FR-019: The system shall import baseline rules derived from public rulesets (e.g., Gitleaks-style TOML).**
Priority: Should-have
Acceptance Criteria:
- Import validates regex safety (no catastrophic backtracking) and stores source and version.

**FR-020: The system shall deduplicate and merge findings across engines.**
Priority: Should-have
Description: Base paper shows low overlap among tools; merging avoids double counting while keeping per-engine attribution.
Acceptance Criteria:
- A finding found by two engines shows both engine names and one fingerprint.

**FR-021: The system shall classify findings into the base paper's categories.**
Priority: Should-have
Acceptance Criteria:
- Categories: Private Key, API Key and Secret, Authentication Key and Token, Generic Secret, Database and Server URL, Password, Username, Other.

### Module F — Risk Scoring and Severity

**FR-022: The system shall compute a severity (Critical/High/Medium/Low/Info) and numeric risk score per finding.**
Priority: Must-have
Description: Inputs include validity status, secret type, present-in-HEAD, repo visibility, detection confidence, and age. Formula documented in Architecture.md.
Acceptance Criteria:
- An `Active` credential outranks an `Unknown`, which outranks an `Inactive`, all else equal.
- Score breakdown is visible in the finding detail.

**FR-023: The system shall display remediation state separately from source-cleanup state.**
Priority: Must-have | Charter ref: O4
Acceptance Criteria:
- Finding shows independent indicators: `in_HEAD`, `in_history`, `credential_status`, `remediation_verified`.
- A secret deleted from HEAD but `Active` is shown as an open exposure (guards NT-1).

### Module G — Findings Dashboard and Detail

**FR-024: The system shall provide a dashboard summarizing findings by severity, status, validity, repository, and trend.**
Priority: Must-have
Acceptance Criteria:
- Widgets: open findings by severity, Active/Inactive/Unknown counts, historical-only count, remediation-verified rate, recent scans.
- Loading, empty, and error states are present.

**FR-025: The system shall provide a filterable, sortable, paginated findings list.**
Priority: Must-have
Acceptance Criteria:
- Filters: severity, status, validity, secret type, repo, branch, rule, engine, date, historical-only.
- Search by file path or fingerprint prefix. Raw secrets are never searchable.

**FR-026: The system shall provide a detailed finding view with masked secret, location, commit context, validity history, remediation timeline, and evidence.**
Priority: Must-have
Acceptance Criteria:
- Secret shown masked (e.g., first 4 + last 2 characters or fingerprint only; configurable, default most restrictive).
- Only a `team_admin` of the owning team sees a **Reveal** control; developers, viewers, auditors and platform admins do not.
- Reveal requires step-up authentication (password re-entry), a mandatory written reason, and is rate-limited.
- The value is shown for a short time (default 30 s), never cached, and every reveal is recorded (who, when, why, team, finding, source, IP) and notifies the other team admins.
- Reveal can be switched off per team or globally in settings.
- Commit link, code context (with the secret masked), and rule explanation are shown.

### Module H — Review Workflow

**FR-027: The system shall let authorized users change a finding's workflow status: Open, In Review, Remediating, Remediated-Verified, False Positive, Accepted Risk, Reopened.**
Priority: Must-have
Acceptance Criteria:
- `False Positive` and `Accepted Risk` require a reason.
- `Remediated-Verified` can be set only by the system after FR-031 passes, not manually.
- Every status change is audited with user, time, old/new value.

**FR-028: The system shall record false-positive decisions and make them available as feedback for rule tuning.**
Priority: Should-have
Acceptance Criteria:
- FP set can be exported and used in evaluation. No raw secrets exported.

### Module I — Rotation/Revocation and Verification

**FR-029: The system shall orchestrate rotation or revocation of a confirmed-Active credential via the provider adapter, only for repositories and accounts flagged as authorized test targets.**
Priority: Must-have | Charter ref: O4, FR-4
Acceptance Criteria:
- Requires explicit confirmation by a `team_admin` of the owning team (or approval by one, see FR-050).
- Refuses if provider account is not on the sandbox allowlist.
- Records requested action, provider response (redacted), and timestamp.

**FR-030: The system shall hold any replacement credential only encrypted (per-team key) or in the team's configured sandbox secret target, make it viewable once by the owning team admin, and never place it in logs, reports, or notifications.**
Priority: Must-have | Charter ref: NFR-3
Acceptance Criteria:
- Replacement material is returned only by the audited one-time reveal for the owning team admin (or delivered directly to the configured secret target) and is purged after first view or TTL (default 24 h).
- After purge only the fingerprint remains.

**FR-031: The system shall independently re-test the original credential after remediation and mark remediation verified only if it no longer authorizes the intended operation.**
Priority: Must-have | Charter ref: O4, FR-4
Acceptance Criteria:
- Verification uses a different code path/call from the rotation call.
- Rotation API "success" alone never marks a finding verified.
- Optionally, a non-destructive check confirms the replacement works.
- Failed or inconclusive verification leaves the finding open and raises an alert.

**FR-032: The system shall handle degraded and failure modes safely and retain recovery evidence.**
Priority: Must-have | Charter ref: FR-7, NT-1…NT-5
Acceptance Criteria:
- For each negative test, the system denies/contains, preserves last valid state, explains the decision, and emits immutable evidence.

### Module J — Alerts and Notifications

**FR-033: The system shall create in-app alerts for: Active credential found, remediation failed/unverified, scan failed/degraded, history not searched, audit/evidence integrity failure.**
Priority: Must-have
Acceptance Criteria:
- Alerts have severity, link to finding/scan, acknowledge/resolve state.

**FR-034: The system shall send email and/or webhook notifications for high-severity alerts.**
Priority: Should-have
Acceptance Criteria:
- Notification payloads contain no secrets. Delivery failures are logged and retried.

### Module K — Reports and Export

**FR-035: The system shall generate scan reports and a remediation-evidence report, exportable as PDF/HTML, CSV, and JSON.**
Priority: Must-have
Acceptance Criteria:
- Reports contain fingerprints and masked values only.
- Evidence report lists the Detect → Validate → Rotate → Verify chain per finding.

**FR-036: The system shall generate an evaluation report with TP/FP/FN, precision, recall, F1, historical recall, validation accuracy, verified invalidation rate, Unknown rate, and end-to-end latency, by condition.**
Priority: Must-have | Charter ref: KPI-1…KPI-6, D5
Acceptance Criteria:
- Condition-wise (representative / boundary / failure) values and uncertainty are shown, not just aggregates.
- Results are labeled "measured" or "not yet measured"; no fabricated values.

### Module L — Evaluation and Acceptance Harness

**FR-037: The system shall include a fixture manager and acceptance harness covering AC-1…AC-4, all KPIs, and NT-1…NT-5.**
Priority: Must-have | Charter ref: D5, O5
Acceptance Criteria:
- Fixtures include ground truth: secret type, Git location, intended live state, expected post-remediation outcome.
- AC-3 evidence partition is reserved before O3 tuning and is read-only for developers.
- A clean-environment script rebuilds O2, O3, the integrated system, and acceptance evidence.

**FR-038: The system shall freeze and record a resource envelope (versions, workload, hardware limits) for reference-vs-contribution comparisons.**
Priority: Must-have | Charter ref: AC-4
Acceptance Criteria:
- Run metadata stores tool versions, config hash, machine info, and seed.

### Module M — Audit Logs

**FR-039: The system shall write an append-only, tamper-evident audit log of security-relevant actions.**
Priority: Must-have | Charter ref: NFR-4, NT-4
Acceptance Criteria:
- Entries hash-chained (each includes the previous entry's hash); verification endpoint detects tampering.
- Logged: login, role changes, repo registration, scans, validation, rotation, status changes, rule changes, exports, secret reveal.

**FR-040: The system shall provide an audit-log viewer with filters and export.**
Priority: Should-have
Acceptance Criteria:
- Filter by user, action, entity, date. Audit entries contain no secrets.

### Module N — Admin and Settings

**FR-041: The system shall provide admin settings for users/roles, provider adapters, sandbox allowlists, scan limits, masking policy, notification channels, and retention.**
Priority: Must-have
Acceptance Criteria:
- Settings validated; changes audited; sensitive values write-only.

**FR-042: The system shall expose health/telemetry indicators (queue depth, scan durations, provider error rates, evidence integrity).**
Priority: Should-have | Charter ref: NFR-6

### Module O — Deferred

**FR-043: Pre-commit hook and CI/CD integration (blocking secrets before they enter history).**
Priority: Won't-have (this version) — documented as future work in the research paper and base paper features F1/F2.

**FR-044: Automated Git history sanitization (BFG / git-filter-repo).**
Priority: Won't-have (this version).

**FR-045: OCR-based scanning of images/PDFs; ML-based false-positive classifier.**
Priority: Won't-have (this version).

**FR-046: Direct SaaS integrations (GitHub/GitLab org-wide scanning, Slack/Jira/Drive).**
Priority: Won't-have (this version); Could-have: GitHub clone via token for a single test repo.

### Charter traceability

| Charter | PRD |
|---------|-----|
| FR-1 Ingest repos, validate provenance | FR-003, FR-004 |
| FR-2 Reproducible O2 reference + oracle | FR-006, FR-007, FR-008 |
| FR-3 Validity subsystem, separately testable | FR-011, FR-012, FR-013 |
| FR-4 Verify rotation | FR-029, FR-030, FR-031 |
| FR-5 Secret scanning | FR-005, FR-016…FR-021 |
| FR-6 Complete demonstrable result | FR-024…FR-026, FR-035, FR-037 + end-to-end demo script |
| FR-7 Detect NT-1 condition, safe response, recovery evidence | FR-023, FR-032 |

## 8. Non-Functional Requirements

| ID | Requirement | Charter ref |
|----|-------------|-------------|
| NFR-P1 | Meet accepted KPI targets under AC-1 and AC-4, including tail values (p95/p99 scan and validation latency) and resource cost. | NFR-1 |
| NFR-P2 | A 1,000-commit fixture repo scans within a documented time budget **[Assumption: ≤ 5 min on the frozen envelope]**; UI list pages respond < 500 ms p95 for 10k findings. | NFR-1 |
| NFR-R1 | Pass every mandatory negative test; a critical failure cannot be hidden by an average. | NFR-2 |
| NFR-R2 | Provider outages produce `Unknown`, never `Inactive`; failed remediation stays open. | NFR-2 |
| NFR-S1 | Least privilege, secret protection, trust boundaries, and fail-secure behaviour are mandatory. | NFR-3 |
| NFR-E1 | Adversarial testing occurs only in an authorised isolated environment with immutable evidence. | NFR-4 |
| NFR-M1 | Version control, automated tests, documented interfaces, configuration validation, clean-environment build. | NFR-5 |
| NFR-O1 | Logs, measurements, health indicators, operator guidance, degraded mode, verified recovery procedure. | NFR-6 |
| NFR-U1 | WCAG 2.1 AA; keyboard-navigable; responsive. | — |
| NFR-C1 | Auditability: every decision (detect, validate, rotate, verify, status change) reconstructable from stored evidence. | NFR-4 |
| NFR-X1 | Extensibility: new provider adapters and detection engines are added without changing the scanning core. | Research paper §V |

## 9. Security and Privacy Requirements

- **SEC-1** Raw secrets are never written to normal logs, API responses, reports, notifications, or screenshots. Store a stable fingerprint (salted HMAC-SHA-256), masked prefix/suffix where necessary, and metadata.
- **SEC-2** Where a raw value must be held (validation/rotation in memory), it is held in memory only for the operation and zeroed/dereferenced after use. If persistence is unavoidable, it is encrypted with an envelope key (AES-256-GCM) and has a short TTL. **[Assumption]**
- **SEC-3** All experiments use researcher-owned accounts, repositories, and secrets. No real third-party credentials. Provider calls go only to allowlisted hosts.
- **SEC-4** Validation endpoints are read-only/minimally invasive; no transactions or data modification; respect rate limits and provider terms.
- **SEC-5** Fail-secure: unsupported/unreachable → `Unknown`; failed remediation → remains open.
- **SEC-6** Secrets for the app itself (DB URL, JWT key, encryption key, provider sandbox tokens) come from environment variables / secret store; `.env` is never committed.
- **SEC-7** Repository contents are treated as untrusted input: clone in a sandboxed workspace, disable Git hooks on clone, limit file sizes, protect against path traversal and regex DoS.
- **SEC-8** Evidence store is append-only and hash-chained; modification is detectable.
- **SEC-9** Provider response bodies are redacted before persistence.
- **SEC-10** OWASP ASVS-aligned controls: CSRF protection, secure cookies/headers, input validation, rate limiting, dependency scanning.
- **SEC-11** Data retention is configurable; evaluation corpus is isolated from public repos unless all test secrets are intentionally non-sensitive.
- **SEC-12** The tool must not become a new leakage source: its own repo is scanned by its own pipeline in CI **[Assumption]**.
- **SEC-13** Team isolation: every data query is filtered by team membership at the repository/service layer; cross-team access returns 404; platform admins and auditors cannot reveal secrets (separation of duties).
- **SEC-14** Every secret reveal and every access to replacement credentials is logged in the audit log and a dedicated `reveal_events` record, with reason, and is visible to the team's admins and auditors.

## 10. Assumptions

- A-1: Evaluation uses synthetic/public fixtures and sandbox accounts (matches charter fallback path).
- A-2: Detection engines Gitleaks and TruffleHog (or equivalent) can be installed as pinned binaries (both are named in the base paper). Final selection is documented in an architecture decision record.
- A-3: The sandbox provider set is small (1 real + 1 mock minimum); coverage of all credential types is not claimed.
- A-4: A team of 3–4 students implements the system (charter recommended team).
- A-5: Single-tenant deployment on a lab server or local Docker.
- A-6: Roles listed in §5 are sufficient; no SSO required.

## 11. Constraints

- Two-semester schedule: CP1 (O1–O2, Gates 1–2) and CP2 (O3–O5, Gates 3–Final).
- Same approved versions, workload, hardware limits, and resource budget for reference vs. final comparisons (AC-4).
- A complete workflow, not isolated components, defines completion.
- Isolated authorised lab; no uncontrolled offensive testing.
- Provider API availability, rate limits, and terms of service.
- Not every credential type has a safe validity endpoint or rotation API (coverage will be incomplete — research paper §IX).

## 12. Success Metrics (charter KPIs)

| KPI | Measure | Target / pass rule (charter) | Guardrail |
|-----|---------|-------------------------------|-----------|
| KPI-1 | Historical secrets found — rubric score 0–100 (0/50/80/100 anchors, ≥ 5 observable criteria, two independent raters) | ≥ 80/100 and ≥ 5 points above O2 reference | No unauthorised/integrity-violating result |
| KPI-2 | Validity determination accuracy (%) | ≥ O2 reference + 3 percentage points, or within 1 point while improving the primary resource KPI by > 20% | same |
| KPI-3 | Rotation completion — rubric score 0–100 | ≥ 80/100 and ≥ 5 points above reference | same |
| KPI-4 | Unsafe or unauthorised outcome count | = 0 in every mandatory and adversarial condition | same |
| KPI-5 | Attack-path detection or prevention rate (%) | ≥ O2 + 3 points, or within 1 point while improving resource KPI > 20% | same |
| KPI-6 | False-positive rate (%) | ≤ 0.80 × O2 reference; no critical condition worse than reference | same |

Supporting metrics from the research paper: precision, recall, F1, historical recall, Unknown rate, verified invalidation rate, end-to-end latency. **Unmeasured values must be shown as "not yet measured."**

## 13. Acceptance Criteria

**Product-level**
- AC-P1: A fixture repo with ≥ 1 secret removed from HEAD but present in history: the system reports it as historical, determines its validity, rotates it in the sandbox, verifies the old credential is dead, and produces an exportable evidence chain — all from the UI, in one demonstrated run (charter FR-6).
- AC-P2: Every negative test NT-1…NT-5 passes (deny/contain, preserve last valid state, explain, emit immutable evidence, recover).
- AC-P3: No raw secret appears in any log, API response, report, or UI view under test (automated leak-check test).
- AC-P4: Clean-environment rebuild reproduces O2, O3, integrated system, and acceptance evidence by a scripted runbook.

**Charter acceptance conditions**
- AC-1 Representative operation: validate detection accuracy and rotation completeness.
- AC-2 Boundary/failure operation: deletion mistaken for remediation; history never searched; detected credentials left valid.
- AC-3 Independent acceptance evidence: isolated authorised environment, explicit allow/deny or ground-truth oracles, independent security review.
- AC-4 Frozen resource envelope: same versions, workload, hardware limits, and budget for reference and final comparisons.

**Mandatory negative tests**

| ID | Condition | Required behaviour |
|----|-----------|--------------------|
| NT-1 | Deletion mistaken for remediation | Finding stays open if the credential is Active; UI shows "deleted from HEAD ≠ remediated" |
| NT-2 | History never searched | Scan cannot report "clean"; status `history_not_searched` + alert |
| NT-3 | Detected credentials left valid | Alert raised; finding remains open/escalated |
| NT-4 | Audit evidence incomplete, mutable, or cannot explain the decision | Integrity check fails loudly; remediation marked unverified |
| NT-5 | Dependency, secret, or configuration change invalidates the threat model | Config-change detection triggers re-validation and a documented review |

Each NT must deny/contain the unsafe action, preserve the last valid state, explain the decision, and emit immutable evidence (fixture ID, precondition, version/config, expected vs. observed, logs, recovery time, residual-risk decision).

**Deliverables (charter D1–D7)** are tracked in the project plan: D1 charter/requirements/boundary/architecture/source-to-claim map; D2 reproducible O2; D3 testable O3; D4 complete system; D5 acceptance harness; D6 versioned repo + evidence manifest + operating guide; D7 final report/paper, poster, demo video, contribution evidence.

## 14. Open Questions / Assumptions Needing Confirmation

| ID | Question | Why it matters |
|----|----------|----------------|
| OQ-1 | Who is the KL deployment stakeholder / operational decision owner? Charter requires a **signed problem-validation record** or **reproduced limitation with versioned evidence** before implementation proceeds, otherwise the project must be replaced or rescoped. | Gate 1 blocker |
| OQ-2 | Which credential providers will be used for validation/rotation (e.g., GitHub PAT, AWS sandbox, Stripe test keys, or only a self-built mock)? | Determines adapter scope and KPI-2/KPI-3 meaning |
| OQ-3 | What are the two O2 reference approaches to compare (e.g., Gitleaks vs TruffleHog vs custom)? | Charter requires ≥ 2 and a documented trade-off |
| OQ-4 | What does "live systems" include beyond credential-validation endpoints (config snapshots, test endpoints, cloud storage)? | FR-015 scope |
| OQ-5 | KPI-5 "attack-path detection or prevention rate" is not defined in the project paper. What counts as an attack path here? | Needed to compute KPI-5 |
| OQ-6 | Is the KPI rubric (0/50/80/100 anchors, ≥ 5 criteria) defined yet, and who are the two independent raters? | KPI-1, KPI-3 |
| OQ-7 | Which fixtures/datasets are authorised (synthetic only, or subsets of SecretBench)? SecretBench contains real leaked secrets; usage must be approved. | Ethics, licence, charter evidence manifest |
| OQ-8 | Deployment target (local Docker, KL lab server, cloud)? | Architecture/deployment |
| OQ-9 | The prompt lists "pull requests" and "environment variables" as sources; the sources don't require them. Confirm Could-have status. | Scope |
| OQ-10 | Whether the "SecureScan" name is to be used in the UI. | Branding |
| OQ-11 | Observation: the SecureScan paper's text reports no measured results yet; the project must produce them. Confirm that the paper will be updated with measured values at CP2. | Reporting |

## 15. Future Enhancements

- Pre-commit hooks and CI/CD gates (shift-left), GitHub Actions integration.
- Automated history sanitization with verification (BFG / git-filter-repo).
- More provider adapters; automated secret rotation playbooks.
- Policy-aware prioritization using repository visibility, privilege, credential age, environment, last-use (research paper §X).
- Ensemble scanning of multiple engines; ML/contextual classifiers for false-positive reduction (e.g., voting classifier or neural approaches cited in the base paper).
- OCR for images/PDFs; scanning of IaC, Docker layers, build artifacts, chat/wiki sources.
- Organization-wide GitHub/GitLab/Bitbucket scanning; SSO; multi-tenancy.
