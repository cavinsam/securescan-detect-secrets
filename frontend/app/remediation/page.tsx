"use client";

import Link from "next/link";
import { BadgeCheck, Clock3, RotateCw } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { MaskedSecret, ValidityBadge } from "@/components/domain/badges";
import { findings } from "@/lib/mock-data";

export default function RemediationPage() {
  return (
    <>
      <PageHeader title="Remediation" description="Approve, rotate or revoke only confirmed sandbox credentials." />
      <div className="mb-6 grid gap-4 sm:grid-cols-3">
        {[["Requested", "2", "text-warning"],["Succeeded", "6", "text-success"],["Unverified", "2", "text-danger"]].map(([label,value,tone]) => <div key={label} className="rounded-xl border border-border bg-surface p-4"><p className="text-xs text-text-muted">{label}</p><p className={`mt-2 text-2xl font-bold ${tone}`}>{value}</p></div>)}
      </div>
      <div className="overflow-hidden rounded-xl border border-border bg-surface">
        <div className="border-b border-border px-5 py-4"><h2 className="text-base font-semibold">Remediation queue</h2></div>
        {findings.slice(0, 3).map((finding) => (
          <div key={finding.id} className="flex flex-col gap-3 border-b border-border px-5 py-4 sm:flex-row sm:items-center">
            <div className="min-w-0 flex-1"><p className="text-sm font-semibold">{finding.type}</p><p className="mt-1 text-xs text-text-muted">{finding.repo} · {finding.path}</p></div>
            <MaskedSecret value={finding.masked} fingerprint={finding.fingerprint} />
            <ValidityBadge value={finding.validity} />
            {finding.status === "Remediated – Verified" ? <span className="inline-flex items-center gap-1 text-xs font-semibold text-success"><BadgeCheck className="h-4 w-4" /> Verified dead</span> : <span className="inline-flex items-center gap-1 text-xs font-semibold text-warning"><Clock3 className="h-4 w-4" /> Approval required</span>}
            <Link href={`/findings/${finding.id}`} className="inline-flex h-9 items-center justify-center gap-2 rounded-md border border-border-strong px-3 text-sm font-semibold"><RotateCw className="h-4 w-4" /> Review</Link>
          </div>
        ))}
      </div>
    </>
  );
}
