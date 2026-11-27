<#
.SYNOPSIS
    CYBER-137 SecureScan — Development helper script for Windows PowerShell.
.DESCRIPTION
    Equivalent to Makefile targets: up, down, migrate, seed, test, lint.
.EXAMPLE
    .\scripts\dev.ps1 up
    .\scripts\dev.ps1 test
#>

param (
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet("up", "down", "migrate", "seed", "test", "lint", "test-backend", "test-frontend", "lint-backend", "lint-frontend")]
    [string]$Command
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot

function Run-Up {
    Write-Host "Starting Docker development services..." -ForegroundColor Cyan
    docker compose -f "$RepoRoot\infra\docker-compose.yml" up -d
}

function Run-Down {
    Write-Host "Stopping Docker development services..." -ForegroundColor Cyan
    docker compose -f "$RepoRoot\infra\docker-compose.yml" down
}

function Run-Migrate {
    Write-Host "Running Alembic migrations..." -ForegroundColor Cyan
    Push-Location "$RepoRoot\backend"
    try {
        alembic upgrade head
    } finally {
        Pop-Location
    }
}

function Run-Seed {
    Write-Host "Seeding is reserved for Stage 2 (roles, admin user, built-in rules)." -ForegroundColor Yellow
}

function Run-TestBackend {
    Write-Host "Running backend tests..." -ForegroundColor Cyan
    Push-Location "$RepoRoot\backend"
    try {
        pytest
    } finally {
        Pop-Location
    }
}

function Run-TestFrontend {
    Write-Host "Running frontend tests..." -ForegroundColor Cyan
    Push-Location "$RepoRoot\frontend"
    try {
        npm test -- --run
    } finally {
        Pop-Location
    }
}

function Run-Test {
    Run-TestBackend
    Run-TestFrontend
}

function Run-LintBackend {
    Write-Host "Running backend lint (ruff + mypy)..." -ForegroundColor Cyan
    Push-Location "$RepoRoot\backend"
    try {
        ruff check .
        ruff format --check .
        mypy app/engine app/providers app/evidence app/risk
    } finally {
        Pop-Location
    }
}

function Run-LintFrontend {
    Write-Host "Running frontend lint..." -ForegroundColor Cyan
    Push-Location "$RepoRoot\frontend"
    try {
        npm run lint
    } finally {
        Pop-Location
    }
}

function Run-Lint {
    Run-LintBackend
    Run-LintFrontend
}

switch ($Command) {
    "up" { Run-Up }
    "down" { Run-Down }
    "migrate" { Run-Migrate }
    "seed" { Run-Seed }
    "test" { Run-Test }
    "test-backend" { Run-TestBackend }
    "test-frontend" { Run-TestFrontend }
    "lint" { Run-Lint }
    "lint-backend" { Run-LintBackend }
    "lint-frontend" { Run-LintFrontend }
}
