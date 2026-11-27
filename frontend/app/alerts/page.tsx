"use client";

import { AlertTriangle, CheckCircle2 } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { alerts } from "@/lib/mock-data";

export default function AlertsPage() {
  return (
    <>
      <PageHeader title="Alerts" description="Active credentials and workflow failures requiring operator attention." />
      <div className="space-y-3">
        {alerts.map((alert) => (
          <div key={alert.id} role={alert.severity === "Critical" ? "alert" : "status"} className={`flex items-start gap-3 rounded-lg border p-4 ${alert.severity === "Critical" ? "border-red-200 bg-red-50" : "border-amber-200 bg-amber-50"}`}>
            {alert.severity === "Critical" ? <AlertTriangle className="h-5 w-5 text-danger" /> : <CheckCircle2 className="h-5 w-5 text-warning" />}
            <div className="flex-1"><p className="text-sm font-semibold">{alert.title}</p><p className="mt-1 text-sm text-text-muted">{alert.detail}</p></div>
            <button className="h-9 rounded-md border border-border-strong bg-surface px-3 text-xs font-semibold">{alert.status === "Open" ? "Acknowledge" : "Resolved"}</button>
          </div>
        ))}
      </div>
    </>
  );
}
