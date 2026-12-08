"use client";

import React, { useEffect, useState } from "react";
import {
  ApiError,
  getMyConsent,
  sendConsentLink,
  type StudentConsent,
} from "@/lib/api";
import { getAccessToken } from "@/lib/auth/token-storage";

type Copy = { title: string; body: string; cta: string | null; tone: "warn" | "ok" };

function copyFor(consent: StudentConsent): Copy | null {
  const who = consent.guardian?.name ?? "your parent/guardian";
  switch (consent.status) {
    case "NOT_REQUIRED":
      return null;
    case "GRANTED":
      return {
        title: "Parental consent granted",
        body: `${who} has approved. If they want to withdraw it, you can resend them the link.`,
        cta: null,
        tone: "ok",
      };
    case "PENDING":
      return {
        title: "Waiting for parental consent",
        body: `We sent a consent link to ${who}. You can take exams once they approve it.`,
        cta: "Resend link",
        tone: "warn",
      };
    case "DECLINED":
      return {
        title: "Parental consent declined",
        body: `${who} declined consent, so exams are disabled. You can ask them to reconsider.`,
        cta: "Send a new link",
        tone: "warn",
      };
    case "WITHDRAWN":
      return {
        title: "Parental consent withdrawn",
        body: "Exam access is disabled. Ask your parent/guardian for new consent.",
        cta: "Send a new link",
        tone: "warn",
      };
    case "EXPIRED":
      return {
        title: "Parental consent needs renewing",
        body: "The earlier consent expired or no longer applies (guardian details or our privacy notice changed).",
        cta: "Send a new link",
        tone: "warn",
      };
    default:
      return {
        title: "Parental consent required",
        body: "Because you are under 18, your parent/guardian must approve before you can take exams.",
        cta: "Send consent link",
        tone: "warn",
      };
  }
}

export function ParentalConsentBanner({
  onSelectTab,
}: {
  onSelectTab?: (tabId: string, subtabId?: string) => void;
}) {
  const [consent, setConsent] = useState<StudentConsent | null>(null);
  const [isSending, setIsSending] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    async function load() {
      // Yield so state updates are not synchronous within the effect.
      await Promise.resolve();
      if (controller.signal.aborted) return;
      const token = getAccessToken();
      if (!token) return;
      try {
        const data = await getMyConsent(token, controller.signal);
        if (!controller.signal.aborted) setConsent(data);
      } catch {
        // The banner is informational; the API still enforces consent.
      }
    }

    void load();
    return () => controller.abort();
  }, [reloadKey]);

  async function handleSend() {
    const token = getAccessToken();
    if (!token) return;
    setIsSending(true);
    setError(null);
    setMessage(null);
    try {
      const result = await sendConsentLink(token);
      const target = [result.sentTo.phone, result.sentTo.email]
        .filter(Boolean)
        .join(" / ");
      setMessage(`Consent link sent to ${target || "your guardian"}.`);
      if (result.debugLink) {
        console.info("[dev] parental consent link:", result.debugLink);
      }
      setReloadKey((key) => key + 1);
    } catch (err) {
      setError(
        err instanceof ApiError || err instanceof Error
          ? err.message
          : "Could not send the consent link."
      );
    } finally {
      setIsSending(false);
    }
  }

  if (!consent) return null;
  const copy = copyFor(consent);
  if (!copy) return null;

  const needsGuardian = !consent.canSendLink && consent.blockedReason;

  return (
    <div
      className={`rounded-2xl border bg-white px-4 py-4 sm:px-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-sm ${
        copy.tone === "ok" ? "border-emerald-200" : "border-amber-300"
      }`}
    >
      <div>
        <p className="text-sm font-black text-slate-900">{copy.title}</p>
        <p className="text-[11px] font-medium text-slate-500 mt-0.5">
          {needsGuardian ? consent.blockedReason : copy.body}
        </p>
        {message ? (
          <p role="status" className="text-[11px] font-semibold text-emerald-700 mt-1">
            {message}
          </p>
        ) : null}
        {error ? (
          <p role="alert" className="text-[11px] font-semibold text-red-600 mt-1">
            {error}
          </p>
        ) : null}
      </div>
      {needsGuardian ? (
        <button
          type="button"
          onClick={() => onSelectTab?.("profile")}
          className="shrink-0 rounded-xl bg-violet-600 px-4 py-2.5 text-[11px] font-extrabold text-white hover:bg-violet-700 cursor-pointer"
        >
          Add guardian details
        </button>
      ) : (
        <button
          type="button"
          disabled={isSending}
          onClick={() => void handleSend()}
          className="shrink-0 rounded-xl bg-violet-600 px-4 py-2.5 text-[11px] font-extrabold text-white hover:bg-violet-700 disabled:opacity-60 cursor-pointer"
        >
          {isSending
            ? "Sending…"
            : copy.cta ?? (consent.status === "GRANTED" ? "Resend manage link" : "Send link")}
        </button>
      )}
    </div>
  );
}
