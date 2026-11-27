import { AlertCircle, AlertTriangle, CircleDot, HelpCircle, KeyRound, Minus, ShieldCheck, ShieldAlert, Info } from "lucide-react";

export type Severity = "critical" | "high" | "medium" | "low" | "info";
export type Validity = "active" | "inactive" | "unknown" | "not_checked";

const severityConfig = {
  critical: { label: "Critical", icon: ShieldAlert, cls: "bg-sev-critical/10 text-sev-critical" },
  high: { label: "High", icon: AlertTriangle, cls: "bg-orange-100 text-sev-high" },
  medium: { label: "Medium", icon: AlertCircle, cls: "bg-yellow-100 text-sev-medium" },
  low: { label: "Low", icon: Info, cls: "bg-blue-100 text-sev-low" },
  info: { label: "Info", icon: CircleDot, cls: "bg-slate-100 text-sev-info" },
};

export function SeverityBadge({ value }: { value: Severity }) {
  const config = severityConfig[value];
  const Icon = config.icon;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2 py-1 text-xs font-semibold ${config.cls}`}>
      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
      {config.label}
    </span>
  );
}

export function ValidityBadge({ value }: { value: Validity }) {
  const config = {
    active: { label: "Active", icon: KeyRound, cls: "bg-red-100 text-val-active" },
    inactive: { label: "Inactive", icon: ShieldCheck, cls: "bg-green-100 text-val-inactive" },
    unknown: { label: "Unknown", icon: HelpCircle, cls: "bg-violet-100 text-val-unknown" },
    not_checked: { label: "Not checked", icon: Minus, cls: "bg-slate-200 text-val-unchecked" },
  }[value];
  const Icon = config.icon;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2 py-1 text-xs font-semibold ${config.cls}`} aria-label={`Validity: ${config.label}`}>
      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
      {config.label}
    </span>
  );
}

export function MaskedSecret({ value, fingerprint }: { value?: string; fingerprint: string }) {
  return (
    <span className="inline-flex max-w-full items-center gap-2 rounded-full border border-border bg-surface-2 px-2.5 py-1 font-mono text-xs" aria-label="Secret value hidden">
      <span>{value ?? `fp:${fingerprint.slice(0, 12)}…`}</span>
    </span>
  );
}
