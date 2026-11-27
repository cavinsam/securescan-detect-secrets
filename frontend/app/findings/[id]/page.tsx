"use client";

import * as Dialog from "@radix-ui/react-dialog";
import * as Tabs from "@radix-ui/react-tabs";
import { useParams } from "next/navigation";
import { useState } from "react";
import { Copy, Eye, EyeOff, FileCode2, KeyRound, Lock, RotateCw, X } from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/page-header";
import { LifecycleStepper } from "@/components/domain/lifecycle";
import { MaskedSecret, SeverityBadge, ValidityBadge } from "@/components/domain/badges";
import { findings } from "@/lib/mock-data";

export default function FindingDetailPage() {
  const { id } = useParams<{ id: string }>();
  const finding = findings.find((item) => item.id === id) ?? findings[0];
  const [revealed, setRevealed] = useState(false);
  const [rotationOpen, setRotationOpen] = useState(false);
  const [confirmation, setConfirmation] = useState("");

  const copyFingerprint = async () => {
    await navigator.clipboard.writeText(`fp:${finding.fingerprint}`);
    toast.success("Fingerprint copied");
  };

  return (
    <>
      <PageHeader breadcrumb="Findings" title={finding.type} description={`${finding.repo} · ${finding.path}:${finding.line}`} action={
        <button onClick={() => setRotationOpen(true)} className="inline-flex h-10 items-center gap-2 rounded-md bg-danger px-4 text-sm font-semibold text-white"><RotateCw className="h-4 w-4" /> Rotate / Revoke</button>
      } />
      <div className="mb-6 grid gap-3 sm:grid-cols-4">
        <div className="rounded-lg border border-border bg-surface p-3"><p className="text-xs text-text-muted">Severity</p><div className="mt-2"><SeverityBadge value={finding.severity} /></div></div>
        <div className="rounded-lg border border-border bg-surface p-3"><p className="text-xs text-text-muted">Validity</p><div className="mt-2"><ValidityBadge value={finding.validity} /></div></div>
        <div className="rounded-lg border border-border bg-surface p-3"><p className="text-xs text-text-muted">Source state</p><p className="mt-2 text-sm font-semibold">{finding.inHead ? "Present in HEAD" : "Removed from HEAD"}</p></div>
        <div className="rounded-lg border border-border bg-surface p-3"><p className="text-xs text-text-muted">Remediation</p><p className="mt-2 text-sm font-semibold">{finding.status === "Remediated – Verified" ? "Remediation verified" : "Not verified"}</p></div>
      </div>
      {finding.validity === "active" ? <div role="alert" className="mb-6 flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 p-4"><KeyRound className="h-5 w-5 text-danger" /><div><p className="text-sm font-semibold text-danger">Credential Active</p><p className="mt-1 text-sm text-text-muted">Removed from the latest file does not mean the credential is remediated.</p></div></div> : null}
      {finding.validity === "unknown" ? <div role="status" className="mb-6 flex items-start gap-3 rounded-lg border border-violet-200 bg-violet-50 p-4"><Lock className="h-5 w-5 text-val-unknown" /><div><p className="text-sm font-semibold text-val-unknown">Validity could not be determined</p><p className="mt-1 text-sm text-text-muted">Treat this credential as exposed.</p></div></div> : null}
      <div className="mb-6 rounded-xl border border-border bg-surface p-5"><LifecycleStepper active={finding.validity === "inactive" ? 4 : 2} /></div>
      <Tabs.Root defaultValue="overview" className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-8">
          <Tabs.List className="flex overflow-x-auto border-b border-border" aria-label="Finding detail sections">
            {["overview","history","validity","remediation","evidence","activity"].map((tab) => <Tabs.Trigger key={tab} value={tab} className="shrink-0 border-b-2 border-transparent px-4 py-3 text-sm font-medium text-text-muted data-[state=active]:border-primary data-[state=active]:text-primary">{tab === "history" ? "History & Locations" : tab[0].toUpperCase() + tab.slice(1)}</Tabs.Trigger>)}
          </Tabs.List>
          <Tabs.Content value="overview" className="mt-5 rounded-xl border border-border bg-surface p-5">
            <div className="flex flex-wrap items-center justify-between gap-3"><MaskedSecret value={finding.masked} fingerprint={finding.fingerprint} /><button onClick={copyFingerprint} className="inline-flex h-9 items-center gap-2 rounded-md border border-border-strong px-3 text-sm"><Copy className="h-4 w-4" /> Copy fingerprint</button></div>
            <div className="mt-5 rounded-lg border border-border bg-surface-2 p-4">
              <div className="mb-3 flex items-center gap-2 text-xs text-text-muted"><FileCode2 className="h-4 w-4" /><span className="font-mono">{finding.path}</span><span>· commit {finding.commit}</span></div>
              <pre className="overflow-x-auto rounded-md bg-slate-950 p-4 font-mono text-xs text-slate-200"><code>{`  16  environment: production\n  17  credential_type: ${finding.type}\n  18  value: ${finding.masked}\n  19  rotation_required: true`}</code></pre>
            </div>
          </Tabs.Content>
          {["history","validity","remediation","evidence","activity"].map((tab) => <Tabs.Content key={tab} value={tab} className="mt-5 rounded-xl border border-border bg-surface p-5"><h2 className="text-base font-semibold">{tab[0].toUpperCase() + tab.slice(1)} timeline</h2><div className="mt-4 space-y-3 text-sm text-text-muted"><p>2026-11-25 16:42 UTC — Event recorded with a redacted evidence reference.</p><p>2026-11-25 16:39 UTC — Detection normalized and deduplicated by fingerprint.</p></div></Tabs.Content>)}
        </div>
        <aside className="lg:col-span-4">
          <div className="rounded-xl border border-border bg-surface p-5">
            <h2 className="text-base font-semibold">Risk score</h2>
            <div className="mt-4 flex items-end justify-between"><p className="text-4xl font-bold">{finding.risk}</p><p className="text-xs text-text-muted">out of 100</p></div>
            <div className="mt-3 h-2 overflow-hidden rounded-full bg-surface-2"><div className="h-full bg-danger" style={{ width: `${finding.risk}%` }} /></div>
            <dl className="mt-5 space-y-2 text-sm"><div className="flex justify-between"><dt className="text-text-muted">Validity</dt><dd className="font-semibold">40%</dd></div><div className="flex justify-between"><dt className="text-text-muted">Secret type</dt><dd className="font-semibold">20%</dd></div><div className="flex justify-between"><dt className="text-text-muted">Exposure</dt><dd className="font-semibold">15%</dd></div></dl>
          </div>
          <div className="mt-4 rounded-xl border border-border bg-surface p-5">
            <h2 className="text-base font-semibold">Secret reveal</h2>
            <p className="mt-1 text-xs text-text-muted">Team admins only. Reveals are audited.</p>
            <button onClick={() => setRevealed(true)} className="mt-4 inline-flex h-10 w-full items-center justify-center gap-2 rounded-md border border-border-strong text-sm font-semibold"><Eye className="h-4 w-4" /> Reveal</button>
            {revealed ? <div role="status" className="mt-3 rounded-md bg-surface-2 p-3"><p className="font-mono text-xs">••••••••••••<span className="ml-2 text-text-muted">(revealed 30s)</span></p><button onClick={() => setRevealed(false)} className="mt-2 inline-flex items-center gap-1 text-xs font-semibold"><EyeOff className="h-3.5 w-3.5" /> Hide now</button></div> : null}
          </div>
        </aside>
      </Tabs.Root>

      <Dialog.Root open={rotationOpen} onOpenChange={setRotationOpen}>
        <Dialog.Portal><Dialog.Overlay className="fixed inset-0 z-50 bg-slate-950/55" /><Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-[calc(100%-32px)] max-w-lg -translate-x-1/2 -translate-y-1/2 rounded-xl border border-border bg-surface p-6 shadow-xl">
          <div className="flex items-center justify-between"><Dialog.Title className="text-lg font-semibold">Rotate or revoke credential</Dialog.Title><Dialog.Close aria-label="Close" className="rounded-md p-2 hover:bg-surface-2"><X className="h-4 w-4" /></Dialog.Close></div>
          <Dialog.Description className="mt-1 text-sm text-text-muted">This action is restricted to sandbox accounts.</Dialog.Description>
          <div className="mt-5 rounded-lg border border-border bg-surface-2 p-4 text-sm"><p><strong>Repository:</strong> {finding.repo}</p><p className="mt-2"><strong>Credential:</strong> <span className="font-mono">{finding.masked}</span></p><p className="mt-2"><strong>Environment:</strong> <span className="text-warning">SANDBOX</span></p></div>
          <label className="mt-4 block text-sm font-medium">Type ROTATE to confirm</label><input value={confirmation} onChange={(event) => setConfirmation(event.target.value)} className="mt-1 h-10 w-full rounded-md border border-border-strong px-3 font-mono text-sm" />
          <div className="mt-5 flex justify-end gap-2"><Dialog.Close asChild><button className="h-10 rounded-md border border-border-strong px-4 text-sm font-semibold">Cancel</button></Dialog.Close><button disabled={confirmation !== "ROTATE"} onClick={() => { setRotationOpen(false); toast.success("Remediation action queued"); }} className="h-10 rounded-md bg-danger px-4 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50">Rotate credential</button></div>
        </Dialog.Content></Dialog.Portal>
      </Dialog.Root>
    </>
  );
}
