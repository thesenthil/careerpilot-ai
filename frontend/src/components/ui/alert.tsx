import { AlertCircle, CheckCircle2, Info } from "lucide-react";
import { cn } from "@/lib/utils";

export function Alert({
  variant = "error",
  title,
  message,
  traceId,
  className,
}: {
  variant?: "error" | "success" | "info";
  title?: string;
  message: string;
  traceId?: string;
  className?: string;
}) {
  const isError = variant === "error";
  const isInfo = variant === "info";
  return (
    <div
      role="alert"
      className={cn(
        "flex items-start gap-3 rounded-xl border p-3.5 text-sm",
        isError
          ? "border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300"
          : isInfo
            ? "border-amber-500/30 bg-amber-500/10 text-amber-800 dark:text-amber-300"
            : "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
        className
      )}
    >
      {isError ? (
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
      ) : isInfo ? (
        <Info className="mt-0.5 h-4 w-4 shrink-0" />
      ) : (
        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
      )}
      <div className="min-w-0 flex-1 space-y-0.5">
        {title && <p className="font-semibold">{title}</p>}
        <p>{message}</p>
        {traceId && (
          <p className="font-mono text-xs opacity-75">trace_id: {traceId}</p>
        )}
      </div>
    </div>
  );
}
