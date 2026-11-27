import { AlertTriangle, Inbox, RefreshCw } from "lucide-react";

export function EmptyState({ title, description, action }: { title: string; description: string; action?: React.ReactNode }) {
  return (
    <div className="flex flex-col items-center rounded-xl border border-border bg-surface px-6 py-12 text-center">
      <Inbox className="mb-3 h-12 w-12 text-text-subtle" />
      <h3 className="text-base font-semibold text-text">{title}</h3>
      <p className="mt-1 max-w-md text-sm text-text-muted">{description}</p>
      {action ? <div className="mt-5">{action}</div> : null}
    </div>
  );
}

export function ErrorState({ message = "We could not load this data.", onRetry }: { message?: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-4">
      <div className="flex items-start gap-3">
        <AlertTriangle className="h-5 w-5 text-danger" />
        <div className="flex-1">
          <p className="text-sm font-semibold text-danger">Request failed</p>
          <p className="mt-1 text-sm text-text-muted">{message}</p>
        </div>
        {onRetry ? (
          <button type="button" onClick={onRetry} className="inline-flex h-9 items-center gap-2 rounded-md border border-border-strong px-3 text-sm font-semibold">
            <RefreshCw className="h-4 w-4" /> Retry
          </button>
        ) : null}
      </div>
    </div>
  );
}

export function LoadingRows({ count = 5 }: { count?: number }) {
  return (
    <div className="space-y-2" aria-busy="true" aria-label="Loading">
      {Array.from({ length: count }).map((_, index) => (
        <div key={index} className="h-12 animate-pulse rounded-md bg-surface-2" />
      ))}
    </div>
  );
}
