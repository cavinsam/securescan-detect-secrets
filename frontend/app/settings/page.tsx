"use client";

import { useState } from "react";
import { Save, ShieldCheck } from "lucide-react";
import { PageHeader } from "@/components/page-header";

export default function SettingsPage() {
  const [masking, setMasking] = useState(true);
  const [reveal, setReveal] = useState(true);
  return (
    <>
      <PageHeader title="Settings" description="Platform controls, provider allowlists and masking policy." />
      <div className="grid gap-6 lg:grid-cols-12">
        <section className="rounded-xl border border-border bg-surface p-5 lg:col-span-7">
          <h2 className="text-base font-semibold">Security policy</h2>
          <div className="mt-5 space-y-5">
            <label className="flex items-center justify-between gap-4"><span><span className="block text-sm font-semibold">Mask secrets in all views</span><span className="text-xs text-text-muted">Prevents raw values in UI, reports and logs.</span></span><input type="checkbox" checked={masking} onChange={(event)=>setMasking(event.target.checked)} /></label>
            <label className="flex items-center justify-between gap-4"><span><span className="block text-sm font-semibold">Allow team-admin reveal</span><span className="text-xs text-text-muted">Requires reason, password re-entry and audit notification.</span></span><input type="checkbox" checked={reveal} onChange={(event)=>setReveal(event.target.checked)} /></label>
            <div><label className="mb-1 block text-sm font-medium">Reveal TTL</label><select className="h-10 w-full rounded-md border border-border-strong px-3 text-sm"><option>30 seconds</option><option>60 seconds</option></select></div>
            <div><label className="mb-1 block text-sm font-medium">Provider allowlist hosts</label><textarea defaultValue="api.mock-provider.local" className="mt-1 min-h-20 w-full rounded-md border border-border-strong p-3 font-mono text-xs" /></div>
          </div>
        </section>
        <aside className="rounded-xl border border-border bg-surface p-5 lg:col-span-5">
          <h2 className="flex items-center gap-2 text-base font-semibold"><ShieldCheck className="h-5 w-5 text-success" /> System health</h2>
          <dl className="mt-5 space-y-3 text-sm">{[["API","Healthy"],["Database","Not checked"],["Redis","Not checked"],["Evidence chain","Verified"],["Queue depth","0"]].map(([key,value]) => <div key={key} className="flex justify-between border-b border-border pb-2"><dt className="text-text-muted">{key}</dt><dd className="font-semibold">{value}</dd></div>)}</dl>
        </aside>
      </div>
      <button className="mt-6 inline-flex h-10 items-center gap-2 rounded-md bg-primary px-4 text-sm font-semibold text-white"><Save className="h-4 w-4" /> Save settings</button>
    </>
  );
}
