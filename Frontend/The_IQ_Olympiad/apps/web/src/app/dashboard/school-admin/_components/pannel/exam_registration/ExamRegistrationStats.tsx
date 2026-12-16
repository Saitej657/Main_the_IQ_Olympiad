"use client";

import { BookOpen, ChevronDown, Users } from "lucide-react";
import { EXAM_FILTER_OPTIONS, ExamFilterChoice } from "./types";

interface ExamRegistrationStatsProps {
  totalRegistrationsCount: number;
  examCount: number;
  examChoice: ExamFilterChoice;
  onExamChoiceChange: (value: ExamFilterChoice) => void;
  customExam: string;
  onCustomExamChange: (value: string) => void;
  examSubtitle: string;
  registrationSubtitle: string;
}

export function ExamRegistrationStats({
  totalRegistrationsCount,
  examCount,
  examChoice,
  onExamChoiceChange,
  customExam,
  onCustomExamChange,
  examSubtitle,
  registrationSubtitle,
}: ExamRegistrationStatsProps) {
  const customInvalid = examChoice === "custom" && customExam.trim().length === 0;

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
      <div className="bg-white rounded-3xl p-6 border-2 border-slate-200/80 flex items-center space-x-5">
        <div className="w-16 h-16 rounded-2xl bg-purple-100/90 text-[#6332ec] flex items-center justify-center shrink-0">
          <Users className="w-8 h-8 stroke-[2]" />
        </div>
        <div>
          <p className="text-base sm:text-lg font-semibold text-slate-600">Total Registrations</p>
          <h2 className="text-4xl sm:text-5xl font-bold text-slate-900 tabular-nums tracking-tight mt-0.5">
            {totalRegistrationsCount.toLocaleString()}
          </h2>
          <p className="text-xs sm:text-sm font-normal text-slate-400 mt-1">{registrationSubtitle}</p>
        </div>
      </div>

      <div className="bg-white rounded-3xl p-6 border-2 border-slate-200/80 flex items-center justify-between gap-4">
        <div className="flex items-center space-x-5 min-w-0">
          <div className="w-16 h-16 rounded-2xl bg-indigo-100/90 text-indigo-600 flex items-center justify-center shrink-0">
            <BookOpen className="w-8 h-8 stroke-[2]" />
          </div>
          <div className="min-w-0">
            <p className="text-base sm:text-lg font-semibold text-slate-600">Exams</p>
            <h2 className="text-4xl sm:text-5xl font-bold text-slate-900 tabular-nums tracking-tight mt-0.5">
              {examCount.toLocaleString()}
            </h2>
            <p className="text-xs sm:text-sm font-normal text-slate-400 mt-1 truncate">{examSubtitle}</p>
          </div>
        </div>
        <div className="flex flex-col items-end gap-2 shrink-0">
          <div className="relative">
            <select
              aria-label="Exam"
              value={examChoice}
              onChange={(event) => onExamChoiceChange(event.target.value as ExamFilterChoice)}
              className="appearance-none bg-slate-50 border border-slate-200 text-xs font-bold text-slate-800 py-2 pl-3 pr-8 rounded-full cursor-pointer hover:border-purple-300 focus:outline-none focus:ring-2 focus:ring-purple-500/20"
            >
              {EXAM_FILTER_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
              <option value="custom">Custom</option>
            </select>
            <ChevronDown className="w-3.5 h-3.5 text-slate-500 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
          </div>
          {examChoice === "custom" && (
            <input
              aria-label="Custom exam name"
              value={customExam}
              onChange={(event) => onCustomExamChange(event.target.value)}
              placeholder="Exam name"
              className={`w-36 bg-white border rounded-lg px-2 py-1.5 text-xs font-bold text-slate-900 focus:outline-none focus:ring-2 focus:ring-purple-500/20 ${
                customInvalid ? "border-rose-300" : "border-slate-200"
              }`}
            />
          )}
        </div>
      </div>
    </div>
  );
}
