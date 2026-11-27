# CYBER-137 — SecureScan

> **Detecting Secrets Across Version Control History and Live Systems**
> A four-stage pipeline: **Detect → Validate → Rotate/Revoke → Verify** with operator UI, evidence chaining, and independent verification.

## 1. Technology Stack

| Technology | What it is used for |
|---|---|
| **TypeScript** | Language used to write the frontend. |
| **React** | Builds the frontend's interactive UI components. |
| **Next.js (App Router)** | Frontend web framework, routing, and application build/runtime. |
| **Node.js 22** | JavaScript runtime used to install, build, and run the frontend. |
| **Tailwind CSS** | Utility-based styling for the frontend. |
| **shadcn/ui** | Reusable frontend component conventions and UI primitives. |
| **TanStack Query / Table** | Frontend server-state fetching and data tables. |
| **React Hook Form, Zod** | Frontend forms and input validation. |
| **Recharts, lucide-react** | Frontend charts and icons. |
| **Python** | Backend language (Python 3.11+; Docker currently uses Python 3.13.1). |
| **FastAPI, Pydantic v2** | Backend HTTP API and request/settings validation. |
| **SQLAlchemy, Alembic** | Database access (ORM) and schema migrations. |
| **Celery, Redis** | Background task workers; Redis is the task broker and result backend. |
| **PostgreSQL 15+** | Main relational database. |
| **Git CLI, GitPython, native detection engine** | Repository/history access and built-in secret scanning. Gitleaks and TruffleHog are configured as intended integrations, but their wrappers are not present in the current dependency manifest. |
| **pytest, pytest-asyncio** | Backend automated and asynchronous tests. |
| **Vitest, React Testing Library** | Frontend unit and component tests. |
| **Ruff** | Python linting and formatting. |
| **mypy** | Python static type checking. |
| **ESLint** | Frontend code linting. |
| **TypeScript (`tsc`)** | Frontend type checking. |
| **Prettier** | Formatting frontend and documentation/configuration files. |
| **Docker, Docker Compose** | Local development services and containerized application setup. |
| **MailHog** | Local development email testing. |

---

## 2. Prerequisites

Verify installed tools before starting:
- **Python:** 3.13.1 (or ≥ 3.11 per [ADR 0001](docs/adr/0001-python-version.md))
- **Node.js:** v22+ (v24.4+ supported)
- **Docker Desktop:** 28+ (with Compose v2)
- **Git:** 2.50+

---

## 3. Environment Setup

Copy `.env.example` to create your local `.env`. Never commit `.env` to version control.

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

```bash
# macOS / Linux / WSL
cp .env.example .env
```

Review `.env` and fill in local development keys. All secrets must have non-placeholder values when running outside `dev` mode.

---

## 4. Running with Docker Compose (Recommended)

### Using PowerShell helper script (Windows)

```powershell
# Start all services (PostgreSQL, Redis, MailHog, API, Celery Worker, Beat, Frontend)
.\scripts\dev.ps1 up

# Run database migrations
.\scripts\dev.ps1 migrate

# Seed baseline data (Stage 2 placeholder)
.\scripts\dev.ps1 seed

# Run all test suites
.\scripts\dev.ps1 test

# Run all linters (Ruff, Mypy, ESLint)
.\scripts\dev.ps1 lint

# Stop all services
.\scripts\dev.ps1 down
```

### Using Makefile

```bash
make up       # Start Docker Compose services
make migrate  # Apply Alembic migrations
make seed     # Seed database (Stage 2)
make test     # Run backend and frontend tests
make lint     # Run backend and frontend linters
make down     # Stop Docker Compose services
```

---

## 5. Running Locally (Without Docker)

### Backend API & Worker

```powershell
cd backend
pip install -e ".[dev]"

# Start FastAPI server
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# In a separate terminal: start Celery worker
celery -A app.workers.celery_app worker -l info -Q scan,validate,remediate,notify,maintenance,eval,default
```

API docs will be available at: `http://127.0.0.1:8000/docs`
Health endpoints:
- Liveness: `http://127.0.0.1:8000/health/live`
- Readiness: `http://127.0.0.1:8000/health/ready`

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Frontend application will be accessible at: `http://localhost:3000`

---

## 6. Testing & Quality Checks

```powershell
# Backend unit & integration tests
cd backend
pytest

# Backend linting & type checks
ruff check .
ruff format --check .
mypy app/engine app/providers app/evidence app/risk

# Frontend tests & linting
cd ../frontend
npm run lint
npm run typecheck
npm test -- --run
```

---

## 7. Pre-Commit Hooks

Install pre-commit hooks before committing:

```powershell
pip install pre-commit detect-secrets
pre-commit install
```

To run against all files:
```powershell
pre-commit run --all-files
```
