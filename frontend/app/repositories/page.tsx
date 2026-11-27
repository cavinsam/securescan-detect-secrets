"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { useState } from "react";
import { Network, Plus, ShieldCheck, X } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { repositories } from "@/lib/mock-data";

export default function RepositoriesPage() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <PageHeader title="Repositories" description="Researcher-controlled repositories and testing authorization." action={
        <Dialog.Root open={open} onOpenChange={setOpen}>
          <Dialog.Trigger asChild><button className="inline-flex h-10 items-center gap-2 rounded-md bg-primary px-4 text-sm font-semibold text-white"><Plus className="h-4 w-4" /> Connect repository</button></Dialog.Trigger>
          <Dialog.Portal><Dialog.Overlay className="fixed inset-0 z-50 bg-slate-950/55" /><Dialog.Content className="fixed left-1/2 top-1/2 z-50 max-h-[90vh] w-[calc(100%-32px)] max-w-xl -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-xl border border-border bg-surface p-6 shadow-xl">
            <div className="flex items-center justify-between"><Dialog.Title className="text-lg font-semibold">Connect repository</Dialog.Title><Dialog.Close aria-label="Close" className="rounded-md p-2 hover:bg-surface-2"><X className="h-4 w-4" /></Dialog.Close></div>
            <Dialog.Description className="mt-1 text-sm text-text-muted">Register a test repository and record provenance.</Dialog.Description>
            <form className="mt-5 space-y-4" onSubmit={(event) => { event.preventDefault(); setOpen(false); }}>
              <div><label className="mb-1 block text-sm font-medium">Repository name</label><input className="h-10 w-full rounded-md border border-border-strong px-3 text-sm" placeholder="project-repo" /></div>
              <div><label className="mb-1 block text-sm font-medium">Source type</label><select className="h-10 w-full rounded-md border border-border-strong px-3 text-sm"><option>Clone URL</option><option>Local path</option></select></div>
              <div><label className="mb-1 block text-sm font-medium">Location</label><input className="h-10 w-full rounded-md border border-border-strong px-3 text-sm" placeholder="https://example.test/repository.git" /></div>
              <label className="flex items-start gap-3 rounded-lg border border-border p-3"><input type="checkbox" className="mt-1" /><span><span className="block text-sm font-semibold">Authorized for testing</span><span className="text-xs text-text-muted">Required before scans or remediation.</span></span></label>
              <div className="flex justify-end gap-2 border-t border-border pt-4"><Dialog.Close asChild><button type="button" className="h-10 rounded-md border border-border-strong px-4 text-sm font-semibold">Cancel</button></Dialog.Close><button type="submit" className="h-10 rounded-md bg-primary px-4 text-sm font-semibold text-white">Register repository</button></div>
            </form>
          </Dialog.Content></Dialog.Portal>
        </Dialog.Root>
      } />
      <div className="overflow-hidden rounded-xl border border-border bg-surface">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] text-left">
            <thead className="bg-surface-2 text-xs font-semibold uppercase text-text-subtle"><tr>{["Repository","Team","Coverage","Findings","Authorization","Actions"].map((h) => <th key={h} className="px-4 py-3">{h}</th>)}</tr></thead>
            <tbody className="divide-y divide-border">
              {repositories.map((repo) => (
                <tr key={repo.id} className="hover:bg-primary-tint/30">
                  <td className="px-4 py-4"><div className="flex items-center gap-3"><div className="flex h-9 w-9 items-center justify-center rounded-md bg-primary-tint text-primary"><Network className="h-4 w-4" /></div><div><p className="font-semibold">{repo.name}</p><p className="text-xs text-text-muted">{repo.source} · {repo.branch}</p></div></div></td>
                  <td className="px-4 py-4 text-sm">{repo.team}</td>
                  <td className="px-4 py-4 text-sm">{repo.commits} commits · {repo.branches} branches</td>
                  <td className="px-4 py-4 text-sm font-semibold">{repo.findings}</td>
                  <td className="px-4 py-4">{repo.authorized ? <span className="inline-flex items-center gap-1 rounded-full bg-green-100 px-2 py-1 text-xs font-semibold text-success"><ShieldCheck className="h-3.5 w-3.5" />Authorized</span> : <span className="rounded-full bg-red-100 px-2 py-1 text-xs font-semibold text-danger">Blocked</span>}</td>
                  <td className="px-4 py-4"><button className="text-sm font-semibold text-primary">Details</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
