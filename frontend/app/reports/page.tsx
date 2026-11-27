"use client";

import { Download, FileJson, FileSpreadsheet, FileText, Plus } from "lucide-react";
import { PageHeader } from "@/components/page-header";

const reports = [
  { name: "checkout-api remediation evidence", type: "Evidence report", format: "PDF/HTML", date: "2026-11-25" },
  { name: "November findings export", type: "Scan report", format: "CSV", date: "2026-11-25" },
  { name: "AC acceptance metrics", type: "Evaluation report", format: "JSON", date: "2026-11-24" },
];

export default function ReportsPage() {
  return (
    <>
      <PageHeader title="Reports" description="Masked scan, evaluation and remediation-evidence exports." action={<button className="inline-flex h-10 items-center gap-2 rounded-md bg-primary px-4 text-sm font-semibold text-white"><Plus className="h-4 w-4" /> Generate report</button>} />
      <div className="grid gap-4 md:grid-cols-3">
        {reports.map((report) => (
          <article key={report.name} className="rounded-xl border border-border bg-surface p-5">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary-tint text-primary">{report.format === "CSV" ? <FileSpreadsheet className="h-5 w-5" /> : report.format === "JSON" ? <FileJson className="h-5 w-5" /> : <FileText className="h-5 w-5" />}</div>
            <h2 className="mt-4 text-sm font-semibold">{report.name}</h2><p className="mt-1 text-xs text-text-muted">{report.type} · {report.format}</p><p className="mt-3 text-xs text-text-subtle">{report.date}</p>
            <button className="mt-4 inline-flex h-9 items-center gap-2 rounded-md border border-border-strong px-3 text-sm font-semibold"><Download className="h-4 w-4" /> Download</button>
          </article>
        ))}
      </div>
    </>
  );
}
