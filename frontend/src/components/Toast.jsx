import React, { useEffect } from "react";
import { CheckCircle2, AlertCircle, X } from "lucide-react";

export function Toast({ toast, onDismiss }) {
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => onDismiss?.(), 4500);
    return () => clearTimeout(t);
  }, [toast, onDismiss]);

  if (!toast) return null;
  const isError = toast.type === "error";

  return (
    <div
      role="status"
      aria-live="polite"
      className={`fixed bottom-20 inset-x-3 z-50 flex items-center gap-3 rounded-2xl border bg-white/95 px-4 py-3 text-sm font-medium shadow-xl backdrop-blur-md sm:inset-x-auto sm:bottom-5 sm:left-1/2 sm:w-max sm:max-w-lg sm:-translate-x-1/2 ${
        isError
          ? "border-rose-200 text-rose-900"
          : "border-slate-200/90 text-slate-900"
      }`}
    >
      {isError ? (
        <AlertCircle className="h-4.5 w-4.5 shrink-0 text-rose-600" />
      ) : (
        <CheckCircle2 className="h-4.5 w-4.5 shrink-0 text-emerald-600" />
      )}
      <p className="flex-1 text-xs leading-snug sm:text-sm">{toast.message}</p>
      <button
        onClick={onDismiss}
        aria-label="Dismiss notification"
        className="shrink-0 rounded-lg p-1 text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-700"
      >
        <X className="h-4 w-4" />
      </button>
    </div>
  );
}
