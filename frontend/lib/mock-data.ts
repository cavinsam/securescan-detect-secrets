export const repositories = [
  { id: "repo-01", name: "checkout-api", team: "Commerce Platform", source: "clone URL", branch: "main", authorized: true, commits: 842, branches: 7, findings: 12, lastScan: "2026-11-25T16:42:00Z" },
  { id: "repo-02", name: "identity-worker", team: "Identity", source: "local fixture", branch: "main", authorized: true, commits: 316, branches: 4, findings: 5, lastScan: "2026-11-25T15:10:00Z" },
  { id: "repo-03", name: "legacy-billing", team: "Commerce Platform", source: "clone URL", branch: "release", authorized: false, findings: 3, commits: 129, branches: 3, lastScan: "2026-11-24T12:20:00Z" },
];

export const findings = [
  { id: "finding-101", severity: "critical" as const, validity: "active" as const, type: "AWS Access Key ID", masked: "AKIA••••••••••7X2P", fingerprint: "3f9ac21e8401", repo: "checkout-api", path: "config/prod.env", line: 18, commit: "b82d91a", branch: "main", status: "Open", historical: true, inHead: false, detected: "2026-11-25T16:42:00Z", risk: 94 },
  { id: "finding-102", severity: "high" as const, validity: "unknown" as const, type: "GitHub Personal Access Token", masked: "ghp_••••••••a9F2", fingerprint: "8d24bc11ef72", repo: "identity-worker", path: "src/auth/client.ts", line: 42, commit: "2caaf14", branch: "main", status: "In Review", historical: false, inHead: true, detected: "2026-11-25T15:10:00Z", risk: 78 },
  { id: "finding-103", severity: "medium" as const, validity: "inactive" as const, type: "Database Password", masked: "db_pass=••••••••", fingerprint: "2aa61dff091c", repo: "checkout-api", path: "deploy/docker-compose.yml", line: 31, commit: "91fe4a1", branch: "release", status: "Remediated – Verified", historical: true, inHead: false, detected: "2026-11-24T09:18:00Z", risk: 52 },
  { id: "finding-104", severity: "low" as const, validity: "not_checked" as const, type: "Generic API Key", masked: "api_key=••••••••", fingerprint: "6ed109a42b77", repo: "legacy-billing", path: "test/fixtures/config.json", line: 8, commit: "ae109cc", branch: "test", status: "False Positive", historical: true, inHead: false, detected: "2026-11-24T12:20:00Z", risk: 24 },
];

export const scans = [
  { id: "scan-501", repo: "checkout-api", status: "Completed", type: "History", engines: "Native, Gitleaks, TruffleHog", coverage: "842 commits · 7 branches", date: "2026-11-25T16:42:00Z", findings: 12 },
  { id: "scan-502", repo: "identity-worker", status: "Degraded", type: "History", engines: "Native, Gitleaks", coverage: "248/316 commits · 4 branches", date: "2026-11-25T15:10:00Z", findings: 5 },
  { id: "scan-503", repo: "legacy-billing", status: "Failed", type: "Current tree", engines: "Native", coverage: "Coverage unavailable", date: "2026-11-24T12:20:00Z", findings: 0 },
];

export const alerts = [
  { id: "alert-1", severity: "Critical", title: "Active credential found", detail: "AWS key remains active after removal from HEAD.", finding: "finding-101", status: "Open" },
  { id: "alert-2", severity: "Warning", title: "Verification failed", detail: "Independent verification could not complete.", finding: "finding-102", status: "Open" },
  { id: "alert-3", severity: "Warning", title: "Scan degraded", detail: "identity-worker scan did not cover every commit.", finding: "", status: "Acknowledged" },
];
