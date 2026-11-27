# docs/OPEN_QUESTIONS.md — CYBER-137 Open Questions

Copied from PRD.md §14. Answers should be recorded here and the PRD updated.

| ID | Question | Why it matters | Status |
|----|----------|----------------|--------|
| OQ-1 | Who is the KL deployment stakeholder / operational decision owner? Charter requires a **signed problem-validation record** or **reproduced limitation with versioned evidence** before implementation proceeds, otherwise the project must be replaced or rescoped. | Gate 1 blocker | ❓ Open |
| OQ-2 | Which credential providers will be used for validation/rotation (e.g., GitHub PAT, AWS sandbox, Stripe test keys, or only a self-built mock)? | Determines adapter scope and KPI-2/KPI-3 meaning | ❓ Open |
| OQ-3 | What are the two O2 reference approaches to compare (e.g., Gitleaks vs TruffleHog vs custom)? | Charter requires ≥ 2 and a documented trade-off | ❓ Open |
| OQ-4 | What does "live systems" include beyond credential-validation endpoints (config snapshots, test endpoints, cloud storage)? | FR-015 scope | ❓ Open |
| OQ-5 | KPI-5 "attack-path detection or prevention rate" is not defined in the project paper. What counts as an attack path here? | Needed to compute KPI-5 | ❓ Open |
| OQ-6 | Is the KPI rubric (0/50/80/100 anchors, ≥ 5 criteria) defined yet, and who are the two independent raters? | KPI-1, KPI-3 | ❓ Open |
| OQ-7 | Which fixtures/datasets are authorised (synthetic only, or subsets of SecretBench)? SecretBench contains real leaked secrets; usage must be approved. | Ethics, licence, charter evidence manifest | ❓ Open |
| OQ-8 | Deployment target (local Docker, KL lab server, cloud)? | Architecture/deployment | ❓ Open |
| OQ-9 | The prompt lists "pull requests" and "environment variables" as sources; the sources don't require them. Confirm Could-have status. | Scope | ❓ Open |
| OQ-10 | Whether the "SecureScan" name is to be used in the UI. | Branding | ❓ Open |
| OQ-11 | Observation: the SecureScan paper's text reports no measured results yet; the project must produce them. Confirm that the paper will be updated with measured values at CP2. | Reporting | ❓ Open |

## Stage 1 Assumptions Recorded Here

| ID | Assumption | Document ref |
|----|-----------|-------------|
| A-S1-01 | Python 3.13.1 used in place of spec-required Python 3.11 (only version available on host). `requires-python = ">=3.11"` kept; deviation recorded in docs/adr/0001-python-version.md. | Agents.md §4, Architecture.md §2 |
| A-S1-02 | `extra = "ignore"` used in pydantic-settings; required variables still fail fast via explicit validator. | Agents.md §9 (updated per user approval) |
| A-S1-03 | `make seed` is a documented placeholder until stage 2 provides the user/role/rule models. | Agents.md §10 |
