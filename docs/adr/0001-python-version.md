# ADR 0001 — Python Runtime Version

**Date:** 2026-10-26
**Status:** Accepted
**Deciders:** Project team
**Requirement refs:** Agents.md §4, Architecture.md §2

## Context

The project specification (Agents.md §4, Architecture.md §2) requires **Python 3.11**.
The host machine used for initial development has **Python 3.13.1** as the only installed
Python interpreter (`python3.11` and `py -3.11` are both unavailable).

## Decision

Proceed with **Python 3.13.1** for initial scaffolding and development.

`pyproject.toml` keeps `requires-python = ">=3.11"` so the project remains buildable
on 3.11+ and the spec requirement is not dropped — it is deferred to be met before the
lab/evaluation environment is frozen (AC-4 resource envelope).

## Consequences

- All dependencies must be verified compatible with 3.11 before the evaluation freeze.
- CI matrix will include 3.11 once Python 3.11 is available on the CI runner.
- Docker images for `api` and `worker` will use `python:3.11-slim` (pinned) so the
  evaluation environment runs the spec-required version even if the dev host does not.
- This deviation must be reviewed at CP1 Gate 1.

## Alternatives Considered

- **Stop and install Python 3.11 first:** viable but blocks immediate progress. Developer
  can install it in parallel; evaluation images already enforce it via Docker.
- **Change spec to 3.13:** rejected — the charter freeze (AC-4) requires a documented
  choice, and 3.11 is the specified version. Changing the spec requires project-owner sign-off.
