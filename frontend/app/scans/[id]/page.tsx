import { CheckCircle2 } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { LifecycleStepper } from "@/components/domain/lifecycle";

export default async function ScanDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <>
      <PageHeader breadcrumb="Scans" title={`Scan ${id}`} description="All-branch history scan coverage and detection comparison." />
      <div className="mb-6 rounded-xl border border-border bg-surface p-5">
        <LifecycleStepper active={1} />
      </div>
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="rounded-xl border border-border bg-surface p-5 lg:col-span-8">
          <h2 className="text-base font-semibold">Coverage</h2>
          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {[["Commits", "842"], ["Branches", "7"], ["Files", "18,204"], ["History", "Covered"]].map(([label, value]) => <div key={label} className="rounded-lg bg-surface-2 p-3"><p className="text-xs text-text-muted">{label}</p><p className="mt-1 text-lg font-bold">{value}</p></div>)}
          </div>
          <div className="mt-5 flex items-center gap-2 rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-success"><CheckCircle2 className="h-4 w-4" /> Every reachable commit and branch was processed.</div>
        </div>
        <div className="rounded-xl border border-border bg-surface p-5 lg:col-span-4">
          <h2 className="text-base font-semibold">Engine comparison</h2>
          <div className="mt-4 space-y-3 text-sm">{[["Native","Precision 82%"],["Gitleaks","Recall 88%"],["TruffleHog","Precision 90%"]].map(([engine,metric]) => <div key={engine} className="flex justify-between border-b border-border pb-2"><span>{engine}</span><span className="font-semibold">{metric}</span></div>)}</div>
        </div>
      </div>
    </>
  );
}
