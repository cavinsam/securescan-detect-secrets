import { FlaskConical, Gauge } from "lucide-react";
import { PageHeader } from "@/components/page-header";

export default function EvaluationPage() {
  const metrics = [
    ["Precision","Not yet measured"],["Recall","Not yet measured"],["F1","Not yet measured"],
    ["Historical recall","Not yet measured"],["Validation accuracy","Not yet measured"],
    ["Verified invalidation","Not yet measured"],["Unknown rate","Not yet measured"],["End-to-end latency","Not yet measured"],
  ];
  return (
    <>
      <PageHeader title="Evaluation" description="Acceptance fixtures, frozen resource envelope and negative-test results." action={<button className="inline-flex h-10 items-center gap-2 rounded-md bg-primary px-4 text-sm font-semibold text-white"><FlaskConical className="h-4 w-4" /> Run acceptance</button>} />
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="rounded-xl border border-border bg-surface p-5 lg:col-span-7">
          <h2 className="text-base font-semibold">KPI metrics</h2>
          <table className="mt-4 w-full text-left"><tbody className="divide-y divide-border">{metrics.map(([metric,value]) => <tr key={metric}><td className="py-3 text-sm text-text-muted">{metric}</td><td className="py-3 text-right text-sm font-semibold">{value}</td></tr>)}</tbody></table>
        </div>
        <div className="rounded-xl border border-border bg-surface p-5 lg:col-span-5">
          <h2 className="flex items-center gap-2 text-base font-semibold"><Gauge className="h-4 w-4" /> Negative tests</h2>
          <div className="mt-4 space-y-3">{["NT-1 Deletion mistaken for remediation","NT-2 History never searched","NT-3 Credentials left valid","NT-4 Evidence integrity","NT-5 Config drift"].map((test) => <div key={test} className="flex items-center justify-between rounded-lg bg-surface-2 p-3 text-sm"><span>{test}</span><span className="text-xs font-semibold text-text-subtle">Not run</span></div>)}</div>
        </div>
      </div>
    </>
  );
}
