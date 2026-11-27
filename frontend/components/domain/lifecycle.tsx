import { Check, Circle, RotateCw, X } from "lucide-react";

const steps = ["Detect", "Validate", "Rotate / Revoke", "Verify"];

export function LifecycleStepper({ active = 1, failed }: { active?: number; failed?: number }) {
  return (
    <ol className="grid grid-cols-2 gap-3 lg:grid-cols-4" aria-label="Credential lifecycle">
      {steps.map((step, index) => {
        const failedStep = failed === index;
        const complete = index < active && !failedStep;
        const isActive = index === active && !failedStep;
        return (
          <li key={step} className="flex items-center gap-2 rounded-lg border border-border bg-surface p-3">
            <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full ${
              failedStep ? "bg-red-100 text-danger" : complete ? "bg-green-100 text-success" : isActive ? "bg-primary-tint text-primary" : "border border-border text-text-subtle"
            }`}>
              {failedStep ? <X className="h-4 w-4" /> : complete ? <Check className="h-4 w-4" /> : isActive ? <RotateCw className="h-4 w-4" /> : <Circle className="h-3.5 w-3.5" />}
            </span>
            <div>
              <p className="text-xs font-semibold text-text">{step}</p>
              <p className="text-[11px] text-text-muted">{failedStep ? "Failed" : complete ? "Done" : isActive ? "In progress" : "Not started"}</p>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
