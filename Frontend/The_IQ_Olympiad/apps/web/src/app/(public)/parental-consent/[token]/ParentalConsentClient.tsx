"use client";

import React, { useEffect, useState } from "react";
import {
  ApiError,
  getConsentByToken,
  submitConsentDecision,
  type ConsentAction,
  type PublicConsent,
} from "@/lib/api";

interface ParentalConsentClientProps {
  token: string;
}

const RELATION_LABEL: Record<string, string> = {
  FATHER: "father",
  MOTHER: "mother",
  GUARDIAN: "legal guardian",
  MENTOR: "mentor",
  OTHER: "guardian",
};

function NoticeList({ title, items }: { title: string; items: string[] }) {
  return (
    <section>
      <h2 className="text-sm font-extrabold text-slate-900">{title}</h2>
      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-600">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  );
}

export function ParentalConsentClient({ token }: ParentalConsentClientProps) {
  const [consent, setConsent] = useState<PublicConsent | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [confirmGuardian, setConfirmGuardian] = useState(false);
  const [pendingAction, setPendingAction] = useState<ConsentAction | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    async function load() {
      try {
        const data = await getConsentByToken(token, controller.signal);
        if (!controller.signal.aborted) setConsent(data);
      } catch (error) {
        if (controller.signal.aborted) return;
        setLoadError(
          error instanceof ApiError || error instanceof Error
            ? error.message
            : "Unable to load this consent request."
        );
      } finally {
        if (!controller.signal.aborted) setIsLoading(false);
      }
    }

    void load();
    return () => controller.abort();
  }, [token]);

  async function handleAction(action: ConsentAction) {
    setActionError(null);
    setPendingAction(action);
    try {
      const updated = await submitConsentDecision(
        token,
        action,
        action === "GRANT" ? confirmGuardian : undefined
      );
      setConsent(updated);
      setConfirmGuardian(false);
    } catch (error) {
      setActionError(
        error instanceof ApiError || error instanceof Error
          ? error.message
          : "Something went wrong. Please try again."
      );
    } finally {
      setPendingAction(null);
    }
  }

  if (isLoading) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center text-sm text-slate-500">
        Loading consent request…
      </div>
    );
  }

  if (loadError || !consent) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center">
        <h1 className="text-xl font-extrabold text-slate-900">
          Consent link unavailable
        </h1>
        <p className="mt-2 text-sm text-slate-600">
          {loadError ?? "This consent link is invalid or has expired."}
        </p>
        <p className="mt-2 text-sm text-slate-500">
          Ask your child to send a new link from their dashboard.
        </p>
      </div>
    );
  }

  const { notice } = consent;
  const relation = RELATION_LABEL[consent.guardianRelation] ?? "guardian";
  const canGrant = consent.availableActions.includes("GRANT");
  const canDecline = consent.availableActions.includes("DECLINE");
  const canWithdraw = consent.availableActions.includes("WITHDRAW");

  const statusMessage: Record<PublicConsent["status"], string | null> = {
    PENDING: null,
    GRANTED: "Consent granted. Thank you. You can withdraw it at any time on this page.",
    DECLINED: "You declined consent. Your child cannot take exams. You can still change your mind below.",
    WITHDRAWN: "Consent withdrawn. Your child's exam access has been disabled.",
  };

  return (
    <div className="mx-auto max-w-2xl px-4 py-10 sm:py-14">
      <h1 className="text-2xl font-extrabold text-slate-900">
        Parental consent for {consent.studentFirstName}
      </h1>
      <p className="mt-2 text-sm text-slate-600">
        Hello {consent.guardianName}. {consent.studentFirstName}
        {consent.schoolName ? ` (${consent.schoolName})` : ""} wants to take
        exams on {notice.controller}. Because they are under 18, we need
        permission from their {relation} before we collect or use their data.
      </p>

      {statusMessage[consent.status] ? (
        <div
          role="status"
          className="mt-5 rounded-xl border border-violet-200 bg-violet-50 px-4 py-3 text-sm font-semibold text-violet-900"
        >
          {statusMessage[consent.status]}
        </div>
      ) : null}

      <div className="mt-6 space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <NoticeList title="Why we use the data" items={notice.purposes} />
        <NoticeList title="What we collect" items={notice.dataCollected} />
        <NoticeList title="Our commitments" items={notice.commitments} />
        <NoticeList title="Your rights" items={notice.rights} />
        {notice.contactEmail ? (
          <p className="text-sm text-slate-600">
            Questions or requests:{" "}
            <a
              className="font-semibold text-violet-700 underline"
              href={`mailto:${notice.contactEmail}`}
            >
              {notice.contactEmail}
            </a>
          </p>
        ) : null}
        <p className="text-xs text-slate-400">Notice version {notice.version}</p>
      </div>

      {actionError ? (
        <p role="alert" className="mt-4 text-sm font-semibold text-red-600">
          {actionError}
        </p>
      ) : null}

      {canGrant ? (
        <label className="mt-6 flex items-start gap-3 text-sm text-slate-700">
          <input
            type="checkbox"
            className="mt-0.5 h-4 w-4 accent-violet-600"
            checked={confirmGuardian}
            onChange={(event) => setConfirmGuardian(event.target.checked)}
          />
          <span>
            I am {consent.studentFirstName}&apos;s parent or legal guardian, I
            have read this notice, and I consent to the processing of my
            child&apos;s personal data as described.
          </span>
        </label>
      ) : null}

      <div className="mt-5 flex flex-wrap gap-3">
        {canGrant ? (
          <button
            type="button"
            disabled={!confirmGuardian || pendingAction !== null}
            onClick={() => void handleAction("GRANT")}
            className="rounded-xl bg-violet-600 px-5 py-2.5 text-sm font-extrabold text-white hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-50 cursor-pointer"
          >
            {pendingAction === "GRANT" ? "Saving…" : "I consent"}
          </button>
        ) : null}
        {canDecline ? (
          <button
            type="button"
            disabled={pendingAction !== null}
            onClick={() => void handleAction("DECLINE")}
            className="rounded-xl border border-slate-300 bg-white px-5 py-2.5 text-sm font-extrabold text-slate-700 hover:bg-slate-50 disabled:opacity-50 cursor-pointer"
          >
            {pendingAction === "DECLINE" ? "Saving…" : "I do not consent"}
          </button>
        ) : null}
        {canWithdraw ? (
          <button
            type="button"
            disabled={pendingAction !== null}
            onClick={() => void handleAction("WITHDRAW")}
            className="rounded-xl border border-red-300 bg-white px-5 py-2.5 text-sm font-extrabold text-red-600 hover:bg-red-50 disabled:opacity-50 cursor-pointer"
          >
            {pendingAction === "WITHDRAW" ? "Saving…" : "Withdraw consent"}
          </button>
        ) : null}
      </div>
    </div>
  );
}
