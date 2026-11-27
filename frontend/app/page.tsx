import Link from "next/link";
import { AlertTriangle, ArrowRight, CheckCircle2, KeyRound, Search } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { scans, alerts } from "@/lib/mock-data";

export default function HomePage() {
  const kpis = [
    { label: "Active credentials", value: "3", detail: "1 critical", href: "/findings?validity=active", icon: KeyRound, tone: "text-danger" },
    { label: "Unknown validity", value: "5", detail: "Treat as exposed", href: "/findings?validity=unknown", icon: AlertTriangle, tone: "text-val-unknown" },
    { label: "Historical-only findings", value: "8", detail: "Removed from HEAD", href: "/findings?historical=true", icon: Search, tone: "text-accent" },
    { label: "Remediation verified", value: "64%", detail: "16 of 25 findings", href: "/remediation", icon: CheckCircle2, tone: "text-success" },
  ];

  return (
    <>
      <PageHeader title="Security dashboard" description="Credential lifecycle overview across your team’s repositories." action={
        <Link href="/scans" className="inline-flex h-10 items-center gap-2 rounded-md bg-primary px-4 text-sm font-semibold text-white">Start scan</Link>
      } />
      <div role="alert" className="mb-6 flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 p-4">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-danger" />
        <div><p className="text-sm font-semibold text-danger">Deleted from HEAD is not remediation</p><p className="mt-1 text-sm text-text-muted">One credential remains active after removal from the latest file.</p></div>
        <Link href="/findings/finding-101" className="ml-auto text-sm font-semibold text-danger">Review finding <ArrowRight className="inline h-4 w-4" /></Link>
      </div>
      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4" aria-label="Key metrics">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <Link key={kpi.label} href={kpi.href} className="rounded-xl border border-border bg-surface p-5 shadow-sm hover:border-border-strong">
              <div className="flex items-center justify-between"><p className="text-xs font-semibold uppercase tracking-wider text-text-subtle">{kpi.label}</p><Icon className={`h-5 w-5 ${kpi.tone}`} /></div>
              <p className="mt-3 text-3xl font-bold text-text">{kpi.value}</p>
              <p className="mt-1 text-xs text-text-muted">{kpi.detail}</p>
            </Link>
          );
        })}
      </section>
      <section className="mt-6 grid gap-6 lg:grid-cols-12">
        <div className="rounded-xl border border-border bg-surface p-5 lg:col-span-7">
          <h2 className="text-base font-semibold">Findings by severity</h2>
          <div className="mt-5 space-y-3">
            {[["Critical", 4, "bg-sev-critical"], ["High", 8, "bg-sev-high"], ["Medium", 10, "bg-sev-medium"], ["Low", 3, "bg-sev-low"], ["Info", 1, "bg-sev-info"]].map(([label, count, color]) => (
              <div key={String(label)} className="grid grid-cols-[70px_1fr_24px] items-center gap-3 text-xs">
                <span className="text-text-muted">{String(label)}</span><div className="h-3 overflow-hidden rounded-full bg-surface-2"><div className={`h-full ${String(color)}`} style={{ width: `${Number(count) * 3.8}%` }} /></div><span className="font-semibold">{String(count)}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="rounded-xl border border-border bg-surface p-5 lg:col-span-5">
          <h2 className="text-base font-semibold">Credential validity</h2>
          <div className="mt-5 grid grid-cols-2 gap-3">
            {[["Active", 3, "text-val-active"], ["Inactive", 9, "text-val-inactive"], ["Unknown", 5, "text-val-unknown"], ["Not checked", 9, "text-val-unchecked"]].map(([label, count, tone]) => (
              <div key={String(label)} className="rounded-lg bg-surface-2 p-3"><p className="text-xs text-text-muted">{String(label)}</p><p className={`mt-1 text-2xl font-bold ${String(tone)}`}>{String(count)}</p></div>
            ))}
          </div>
        </div>
      </section>
      <section className="mt-6 grid gap-6 lg:grid-cols-12">
        <div className="rounded-xl border border-border bg-surface lg:col-span-7">
          <div className="flex items-center justify-between border-b border-border px-5 py-4"><h2 className="text-base font-semibold">Recent scans</h2><Link href="/scans" className="text-sm font-semibold text-primary">View all</Link></div>
          <div className="divide-y divide-border">
            {scans.map((scan) => <Link key={scan.id} href={`/scans/${scan.id}`} className="flex items-center gap-3 px-5 py-3 hover:bg-primary-tint/40"><div className="min-w-0 flex-1"><p className="truncate text-sm font-semibold">{scan.repo}</p><p className="text-xs text-text-muted">{scan.coverage}</p></div><span className={`text-xs font-semibold ${scan.status === "Completed" ? "text-success" : scan.status === "Failed" ? "text-danger" : "text-warning"}`}>{scan.status}</span></Link>)}
          </div>
        </div>
        <div className="rounded-xl border border-border bg-surface lg:col-span-5">
          <div className="flex items-center justify-between border-b border-border px-5 py-4"><h2 className="text-base font-semibold">Open alerts</h2><Link href="/alerts" className="text-sm font-semibold text-primary">View all</Link></div>
          <div className="divide-y divide-border">
            {alerts.filter((a) => a.status === "Open").map((alert) => <Link key={alert.id} href={alert.finding ? `/findings/${alert.finding}` : "/alerts"} className="block px-5 py-3 hover:bg-primary-tint/40"><p className="text-sm font-semibold">{alert.title}</p><p className="mt-1 text-xs text-text-muted">{alert.detail}</p></Link>)}
          </div>
        </div>
      </section>
    </>
  );
}
