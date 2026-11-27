"use client";

import Link from "next/link";
import { useState } from "react";
import { AlertTriangle, CheckCircle2, Play, XCircle } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { scans } from "@/lib/mock-data";

export default function ScansPage() {
  const [started, setStarted] = useState(false);
  return (
    <>
      <PageHeader title="Scans" description="Working-tree and all-branch history coverage." action={
        <button onClick={() => setStarted(true)} className="inline-flex h-10 items-center gap-2 rounded-md bg-primary px-4 text-sm font-semibold text-white"><Play className="h-4 w-4" /> Start scan</button>
      } />
      {started ? (
        <div className="mb-6 rounded-xl border border-amber-200 bg-amber-50 p-5" role="status">
          <div className="flex items-center justify-between"><div><p className="text-sm font-semibold text-warning">Scanning history</p><p className="mt-1 text-xs text-text-muted">Cloning → Mapping refs → Scanning commits · 64% complete</p></div><button className="inline-flex h-9 items-center gap-2 rounded-md border border-border-strong bg-surface px-3 text-sm font-semibold"><XCircle className="h-4 w-4" /> Cancel</button></div>
          <div className="mt-4 h-2 rounded-full bg-white"><div className="h-full w-[64%] rounded-full bg-primary" /></div>
        </div>
      ) : null}
      <div className="overflow-hidden rounded-xl border border-border bg-surface">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px]">
            <thead className="bg-surface-2 text-left text-xs font-semibold uppercase text-text-subtle"><tr>{["Repository","Status","Coverage","Engines","Findings",""].map((h) => <th key={h} className="px-4 py-3">{h}</th>)}</tr></thead>
            <tbody className="divide-y divide-border">
              {scans.map((scan) => (
                <tr key={scan.id} className="hover:bg-primary-tint/30">
                  <td className="px-4 py-4"><p className="font-semibold">{scan.repo}</p><p className="text-xs text-text-muted">{scan.type} · {new Date(scan.date).toLocaleString()}</p></td>
                  <td className="px-4 py-4"><span className={`inline-flex items-center gap-1.5 text-xs font-semibold ${scan.status === "Completed" ? "text-success" : scan.status === "Failed" ? "text-danger" : "text-warning"}`}>{scan.status === "Completed" ? <CheckCircle2 className="h-4 w-4" /> : scan.status === "Failed" ? <XCircle className="h-4 w-4" /> : <AlertTriangle className="h-4 w-4" />}{scan.status}</span></td>
                  <td className="px-4 py-4 text-sm">{scan.coverage}</td>
                  <td className="px-4 py-4 text-xs text-text-muted">{scan.engines}</td>
                  <td className="px-4 py-4 text-sm font-semibold">{scan.findings}</td>
                  <td className="px-4 py-4"><Link href={`/scans/${scan.id}`} className="text-sm font-semibold text-primary">Details</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
