import type { ReactNode } from "react";

export function PageHeader({ title, description, action, breadcrumb }: { title: string; description?: string; action?: ReactNode; breadcrumb?: string }) {
  return (
    <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        {breadcrumb ? <p className="mb-1 text-xs font-medium text-text-subtle">{breadcrumb}</p> : null}
        <h1 className="text-2xl font-bold tracking-tight text-text sm:text-[32px] sm:leading-10">{title}</h1>
        {description ? <p className="mt-1 max-w-2xl text-sm text-text-muted">{description}</p> : null}
      </div>
      {action ? <div className="shrink-0">{action}</div> : null}
    </div>
  );
}
