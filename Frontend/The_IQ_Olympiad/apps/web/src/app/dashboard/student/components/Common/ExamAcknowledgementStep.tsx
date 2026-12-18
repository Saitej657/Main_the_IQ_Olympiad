"use client";

import React, { useState } from "react";

export const EXAM_ACKNOWLEDGEMENT_STATEMENTS = [
  "I have read and understood all the examination instructions and rules.",
  "I will not switch browser tabs, change windows, minimise the browser or exit full-screen mode during the examination.",
  "I will not access other websites, applications, mobile phones, books, notes or external resources during the examination unless expressly permitted.",
  "I understand that restricted browser activities may be recorded and reviewed under the IQ Olympiad examination integrity policy.",
  "I understand that the examination duration is 50 minutes and the timer will start automatically when I begin.",
  "I understand that I cannot return to a previous question after proceeding to the next question.",
  "I understand that my answers are saved automatically and the examination will be submitted automatically when the timer expires.",
  "I understand that once the examination is submitted, it cannot be reopened or modified.",
  "I accept responsibility for following all examination rules and maintaining the integrity of the examination.",
] as const;

const MANDATORY_CONFIRMATION =
  "I have carefully read and understood the examination instructions. I agree to follow all examination rules and regulations and confirm that I am ready to begin the examination.";

interface ExamAcknowledgementStepProps {
  onBack: () => void;
  onStartExam: () => void;
  isStarting?: boolean;
  startError?: string | null;
}

export function ExamAcknowledgementStep({
  onBack,
  onStartExam,
  isStarting = false,
  startError = null,
}: ExamAcknowledgementStepProps) {
  const [accepted, setAccepted] = useState(false);
  const canStart = accepted && !isStarting;

  return (
    <div className="w-full max-w-full min-w-0 box-border flex-1 flex flex-col items-center overflow-x-clip">
      <div className="bg-white rounded-2xl p-4 sm:p-6 border border-slate-100 shadow-sm w-full max-w-3xl min-w-0 box-border flex flex-col gap-4 animate-in fade-in duration-200 overflow-x-clip">
        <div className="flex flex-col items-center text-center gap-1.5 min-w-0 max-w-full">
          <p className="text-[11px] sm:text-xs font-black tracking-[0.18em] text-violet-600 uppercase">
            The IQ Olympiad
          </p>
          <h2 className="text-base sm:text-lg font-black text-slate-900 tracking-tight uppercase">
            Examination Acknowledgement & Declaration
          </h2>
          <p className="text-[11px] sm:text-xs font-bold text-slate-700">
            50 Questions <span className="text-slate-300">|</span> 50 Minutes{" "}
            <span className="text-slate-300">|</span> 100 Marks
          </p>
          <p className="text-[11px] sm:text-xs font-semibold text-slate-500 max-w-xl leading-relaxed">
            Before starting the examination, please read and acknowledge the examination rules and guidelines.
          </p>
        </div>

        <div className="min-w-0 max-w-full space-y-2">
          <h3 className="text-xs sm:text-sm font-black text-slate-900">Student Acknowledgement</h3>
          <p className="text-[11px] sm:text-xs font-semibold text-slate-600">I hereby confirm that:</p>
          <div className="flex flex-col gap-1 min-w-0 max-w-full">
            {EXAM_ACKNOWLEDGEMENT_STATEMENTS.map((statement) => (
              <div
                key={statement}
                className="flex items-start gap-2 py-1.5 px-2 sm:px-2.5 rounded-lg bg-slate-50/80 border border-slate-200/70 min-w-0 max-w-full box-border"
              >
                <span className="mt-1 size-1.5 rounded-full bg-violet-600 shrink-0" />
                <span className="text-[11px] sm:text-xs font-semibold text-slate-800 min-w-0 flex-1 break-words [overflow-wrap:anywhere] leading-snug">
                  {statement}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="min-w-0 max-w-full space-y-2 border-t border-slate-100 pt-3">
          <h3 className="text-xs sm:text-sm font-black text-slate-900">Final Declaration</h3>
          <p className="text-[11px] sm:text-xs font-bold text-violet-700">Mandatory Confirmation:</p>
          <label className="flex items-start gap-2.5 py-2.5 px-2.5 sm:px-3 rounded-lg border border-violet-200 bg-violet-50/60 cursor-pointer min-w-0">
            <input
              type="checkbox"
              checked={accepted}
              onChange={(event) => setAccepted(event.target.checked)}
              className="mt-0.5 size-4 shrink-0 accent-violet-600 cursor-pointer"
            />
            <span className="text-[11px] sm:text-xs font-bold text-slate-800 leading-snug">
              {MANDATORY_CONFIRMATION}
            </span>
          </label>
        </div>

        {startError ? (
          <p className="text-[11px] font-semibold text-rose-600 text-center">{startError}</p>
        ) : null}

        <button
          type="button"
          onClick={onStartExam}
          disabled={!canStart}
          className={`w-full max-w-full py-2.5 sm:py-3 px-3 rounded-xl font-extrabold text-xs sm:text-sm tracking-wide transition-all box-border ${
            canStart
              ? "bg-gradient-to-r from-violet-600 via-indigo-600 to-purple-600 text-white shadow-md shadow-violet-600/25 hover:brightness-105 active:scale-[0.99] cursor-pointer"
              : "bg-slate-200 text-slate-400 cursor-not-allowed"
          }`}
        >
          {isStarting ? "STARTING EXAM…" : "START EXAM"}
        </button>

        <div className="text-center space-y-2">
          <p className="text-[10px] sm:text-[11px] font-semibold text-slate-500 leading-relaxed">
            By clicking START EXAM, I acknowledge and accept the above examination rules and conditions.
          </p>
          <button
            type="button"
            onClick={onBack}
            disabled={isStarting}
            className="text-[11px] font-bold text-violet-700 hover:text-violet-800 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Back to instructions
          </button>
          <p className="text-[10px] sm:text-[11px] font-black tracking-[0.14em] text-slate-800 uppercase">
            IQ Olympiad – Excel. Compete. Achieve.
          </p>
        </div>
      </div>
    </div>
  );
}
