"use client";

import Link from "next/link";
import { Search } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { MaskedSecret, SeverityBadge, ValidityBadge } from "@/components/domain/badges";
import { findings } from "@/lib/mock-data";

export default function FindingsPage() {
  return (
    <>
      <PageHeader title="Findings" description="Masked findings across repositories and Git history." />
      <div className="mb-4 flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-text-subtle" /><input role="search" placeholder="Search by file path or fingerprint…" className="h-10 w-full rounded-md border border-border-strong pl-9 pr-3 text-sm" /></div>
        <select className="h-10 rounded-md border border-border-strong px-3 text-sm"><option>All severities</option><option>Critical</option><option>High</option></select>
        <select className="h-10 rounded-md border border-border-strong px-3 text-sm"><option>All validity</option><option>Active</option><option>Unknown</option></select>
        <select className="h-10 rounded-md border border-border-strong px-3 text-sm"><option>All repositories</option></select>
      </div>
      <div className="overflow-hidden rounded-xl border border-border bg-surface">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[980px] text-left">
            <thead className="bg-surface-2 text-xs font-semibold uppercase text-text-subtle"><tr>{["Severity","Validity","Secret","Location","Commit","Status","Detected",""].map((h) => <th key={h} className="px-4 py-3">{h}</th>)}</tr></thead>
            <tbody className="divide-y divide-border">
              {findings.map((finding) => (
                <tr key={finding.id} className="hover:bg-primary-tint/30">
                  <td className="px-4 py-3"><SeverityBadge value={finding.severity} /></td>
                  <td className="px-4 py-3"><ValidityBadge value={finding.validity} /></td>
                  <td className="px-4 py-3"><MaskedSecret value={finding.masked} fingerprint={finding.fingerprint} /><p className="mt-1 text-xs text-text-muted">{finding.type}</p></td>
                  <td className="px-4 py-3"><p className="max-w-[220px] truncate font-mono text-xs">{finding.path}:{finding.line}</p><p className="mt-1 text-xs text-text-muted">{finding.repo}</p></td>
                  <td className="px-4 py-3 font-mono text-xs">{finding.commit}</td>
                  <td className="px-4 py-3"><p className="text-xs font-semibold">{finding.status}</p>{finding.historical ? <span className="mt-1 inline-block rounded bg-violet-100 px-1.5 py-0.5 text-[10px] font-semibold text-val-unknown">Historical only</span> : null}</td>
                  <td className="px-4 py-3 text-xs text-text-muted">{new Date(finding.detected).toLocaleDateString()}</td>
                  <td className="px-4 py-3"><Link href={`/findings/${finding.id}`} className="text-sm font-semibold text-primary">Open</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="flex items-center justify-between border-t border-border px-4 py-3 text-xs text-text-muted"><span>Showing 1–4 of 26 findings</span><div className="flex gap-1"><button className="h-8 rounded border border-border px-3">Previous</button><button className="h-8 rounded border border-border px-3">Next</button></div></div>
      </div>
    </>
  );
}
