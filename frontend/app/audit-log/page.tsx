"use client";

import { BadgeCheck, Download, Search } from "lucide-react";
import { PageHeader } from "@/components/page-header";

const entries = [
  { actor:"Meena Shah", action:"Finding status changed", entity:"finding-101", detail:"Open → In Review", time:"2026-11-25 16:44 UTC" },
  { actor:"Meena Shah", action:"Remediation requested", entity:"finding-101", detail:"Action: revoke", time:"2026-11-25 16:43 UTC" },
  { actor:"System", action:"Scan completed", entity:"scan-501", detail:"842 commits · 7 branches", time:"2026-11-25 16:42 UTC" },
  { actor:"Dev User", action:"Secret reveal", entity:"finding-103", detail:"Reason recorded · notification sent", time:"2026-11-24 09:18 UTC" },
];

export default function AuditLogPage() {
  return (
    <>
      <PageHeader title="Audit log" description="Tamper-evident security and configuration events." action={<button className="inline-flex h-10 items-center gap-2 rounded-md border border-border-strong px-4 text-sm font-semibold"><Download className="h-4 w-4" /> Export</button>} />
      <div className="mb-4 flex items-center justify-between rounded-lg border border-green-200 bg-green-50 p-3"><span className="flex items-center gap-2 text-sm font-semibold text-success"><BadgeCheck className="h-5 w-5" /> Evidence chain verified</span><span className="text-xs text-text-muted">Latest sequence 18,402</span></div>
      <div className="mb-4 relative"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-text-subtle" /><input role="search" placeholder="Filter audit log…" className="h-10 w-full rounded-md border border-border-strong pl-9 pr-3 text-sm" /></div>
      <div className="overflow-hidden rounded-xl border border-border bg-surface">
        <table className="w-full text-left"><thead className="bg-surface-2 text-xs uppercase text-text-subtle"><tr>{["Time","Actor","Action","Entity","Change"].map((h)=><th key={h} className="px-4 py-3">{h}</th>)}</tr></thead><tbody className="divide-y divide-border">{entries.map((entry)=><tr key={entry.time}><td className="px-4 py-4 text-xs text-text-muted">{entry.time}</td><td className="px-4 py-4 text-sm font-semibold">{entry.actor}</td><td className="px-4 py-4 text-sm">{entry.action}</td><td className="px-4 py-4 font-mono text-xs">{entry.entity}</td><td className="px-4 py-4 text-sm text-text-muted">{entry.detail}</td></tr>)}</tbody></table>
      </div>
    </>
  );
}
