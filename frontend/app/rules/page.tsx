"use client";

import { useState } from "react";
import { Check, Plus, TestTube2 } from "lucide-react";
import { PageHeader } from "@/components/page-header";

const rules = [
  { key: "aws-access-key-id", type: "AWS Access Key ID", version: 3, enabled: true, confidence: "96%" },
  { key: "github-pat", type: "GitHub Personal Access Token", version: 2, enabled: true, confidence: "94%" },
  { key: "generic-api-key", type: "Generic API Key", version: 5, enabled: false, confidence: "72%" },
];

export default function RulesPage() {
  const [selected, setSelected] = useState(rules[0]);
  return (
    <>
      <PageHeader title="Detection rules" description="Versioned patterns with positive and negative test validation." action={<button className="inline-flex h-10 items-center gap-2 rounded-md bg-primary px-4 text-sm font-semibold text-white"><Plus className="h-4 w-4" /> New rule</button>} />
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="overflow-hidden rounded-xl border border-border bg-surface lg:col-span-7">
          <table className="w-full text-left"><thead className="bg-surface-2 text-xs uppercase text-text-subtle"><tr><th className="px-4 py-3">Rule</th><th className="px-4 py-3">Version</th><th className="px-4 py-3">Status</th><th className="px-4 py-3">Confidence</th></tr></thead><tbody className="divide-y divide-border">{rules.map((rule) => <tr key={rule.key} onClick={() => setSelected(rule)} className="cursor-pointer hover:bg-primary-tint/30"><td className="px-4 py-4"><p className="font-mono text-xs">{rule.key}</p><p className="mt-1 text-xs text-text-muted">{rule.type}</p></td><td className="px-4 py-4 text-sm">v{rule.version}</td><td className="px-4 py-4"><span className={`rounded-full px-2 py-1 text-xs font-semibold ${rule.enabled ? "bg-green-100 text-success" : "bg-slate-200 text-text-muted"}`}>{rule.enabled ? "Enabled" : "Disabled"}</span></td><td className="px-4 py-4 text-sm">{rule.confidence}</td></tr>)}</tbody></table>
        </div>
        <div className="rounded-xl border border-border bg-surface p-5 lg:col-span-5">
          <h2 className="text-base font-semibold">{selected.key}</h2>
          <label className="mt-4 block text-sm font-medium">Regex</label><textarea defaultValue="\\bAKIA[0-9A-Z]{16}\\b" className="mt-1 min-h-24 w-full resize-y rounded-md border border-border-strong bg-slate-950 p-3 font-mono text-xs text-slate-100" />
          <label className="mt-4 block text-sm font-medium">Positive test</label><input className="mt-1 h-10 w-full rounded-md border border-border-strong px-3 font-mono text-xs" defaultValue="AKIA_SYNTHETIC_TEST_1234" />
          <label className="mt-4 block text-sm font-medium">Negative test</label><input className="mt-1 h-10 w-full rounded-md border border-border-strong px-3 font-mono text-xs" defaultValue="AKIA_placeholder_example" />
          <button className="mt-4 inline-flex h-10 items-center gap-2 rounded-md border border-border-strong px-4 text-sm font-semibold"><TestTube2 className="h-4 w-4" /> Run test panel</button>
          <div className="mt-3 flex items-center gap-2 rounded-md border border-green-200 bg-green-50 p-3 text-xs text-success"><Check className="h-4 w-4" /> Test fixtures passed. Rule may be enabled.</div>
        </div>
      </div>
    </>
  );
}
