"use client";

import { useEffect } from "react";
import { AlertCircle, CheckCircle2, X } from "lucide-react";

export type ToastVariant = "success" | "error";

export interface ToastState {
  message: string;
  variant: ToastVariant;
}

interface ToastNotificationProps {
  toast: ToastState | null;
  onClose: () => void;
  durationMs?: number;
}

/**
 * Floating auto-dismissing toast notification for success and error feedback.
 */
export function ToastNotification({
  toast,
  onClose,
  durationMs = 3500,
}: ToastNotificationProps) {
  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(onClose, durationMs);
    return () => window.clearTimeout(timer);
  }, [toast, durationMs, onClose]);

  if (!toast) return null;

  const isError = toast.variant === "error";

  return (
    <div
      role="status"
      aria-live="polite"
      className={`fixed bottom-6 right-6 z-50 px-4 py-3 rounded-2xl shadow-xl border text-xs sm:text-sm font-bold flex items-center gap-2.5 max-w-sm animate-in fade-in slide-in-from-bottom-2 duration-200 ${
        isError
          ? "bg-red-600 text-white border-red-500"
          : "bg-slate-900 text-white border-slate-700"
      }`}
    >
      {isError ? (
        <AlertCircle className="w-4 h-4 shrink-0 text-white" />
      ) : (
        <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-400" />
      )}
      <span className="flex-1 leading-snug">{toast.message}</span>
      <button
        type="button"
        onClick={onClose}
        className="p-0.5 rounded-lg opacity-80 hover:opacity-100 transition-opacity cursor-pointer"
        aria-label="Dismiss notification"
      >
        <X className="w-4 h-4" />
      </button>
    </div>
  );
}
