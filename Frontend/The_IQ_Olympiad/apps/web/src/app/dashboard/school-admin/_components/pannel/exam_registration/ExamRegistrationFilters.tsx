"use client";

import React, { useMemo, useState } from "react";
import { Search, ChevronDown, Calendar as CalendarIcon, Download, X, Check, ChevronLeft, ChevronRight } from "lucide-react";
import { academicYearOfDate, isAcademicYear } from "@/lib/academicYear";
import { classNumberFromCustom, classOrdinal } from "../../common/classStats";

export interface RegistrationDateRange {
  start: Date;
  end: Date;
}

interface ExamRegistrationFiltersProps {
  searchTerm: string;
  setSearchTerm: (val: string) => void;
  classChoice: string;
  setClassChoice: (val: string) => void;
  customClass: string;
  setCustomClass: (val: string) => void;
  dateRange: RegistrationDateRange | null;
  onDateRangeChange: (range: RegistrationDateRange | null) => void;
  onExport?: () => void;
  exporting?: boolean;
}

const CLASS_OPTIONS = Array.from({ length: 12 }, (_, index) => {
  const classNumber = index + 1;
  return { value: String(classNumber), label: `${classOrdinal(classNumber)} Class` };
});

function startOfDay(date: Date): Date {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate());
}

function sameDay(left: Date, right: Date): boolean {
  return startOfDay(left).getTime() === startOfDay(right).getTime();
}

function formatDay(date: Date): string {
  return date.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function parseRegistrationDate(value: string): Date | null {
  const trimmed = value.trim();
  if (!trimmed || trimmed === "-") return null;
  const iso = trimmed.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (iso) return new Date(Number(iso[1]), Number(iso[2]) - 1, Number(iso[3]));
  const dayMonthYear = trimmed.match(/^(\d{1,2})[/. -](\d{1,2})[/. -](\d{4})/);
  if (dayMonthYear) {
    return new Date(
      Number(dayMonthYear[3]),
      Number(dayMonthYear[2]) - 1,
      Number(dayMonthYear[1]),
    );
  }
  if (!/\d{4}/.test(trimmed)) return null;
  const parsed = new Date(trimmed);
  return Number.isNaN(parsed.getTime()) ? null : startOfDay(parsed);
}

export function registrationInDateRange(
  value: string,
  range: RegistrationDateRange | null,
): boolean {
  if (!range) return true;
  const date = parseRegistrationDate(value);
  if (!date) return false;
  const day = startOfDay(date).getTime();
  return day >= startOfDay(range.start).getTime() && day <= startOfDay(range.end).getTime();
}

export function registrationMatchesYear(
  academicYear: string | undefined,
  registrationDate: string,
  selectedYear: string,
  yearChoice: string,
): boolean {
  if (yearChoice === "custom" && !selectedYear) return false;
  if (!selectedYear) return true;
  const stored = academicYear?.trim() ?? "";
  if (isAcademicYear(stored)) return stored === selectedYear;
  const date = parseRegistrationDate(registrationDate);
  if (!date) return false;
  return academicYearOfDate(date) === selectedYear;
}

function compactRoll(value: string): string {
  return value.trim().toLowerCase().replace(/[\s-]+/g, "");
}

/** Name or roll number, partial and case-insensitive. "4" also matches roll 004. */
export function registrationMatchesSearch(
  studentName: string,
  rollNumber: string,
  query: string,
): boolean {
  const needle = query.trim().toLowerCase().replace(/\s+/g, " ");
  if (!needle) return true;

  const name = studentName.trim().toLowerCase().replace(/\s+/g, " ");
  if (name.includes(needle)) return true;

  const roll = compactRoll(rollNumber);
  const rollNeedle = compactRoll(needle);
  if (!roll || !rollNeedle) return false;
  if (roll.includes(rollNeedle)) return true;

  if (!/^\d+$/.test(rollNeedle)) return false;
  const rollDigits = roll.replace(/\D/g, "").replace(/^0+/, "");
  const needleDigits = rollNeedle.replace(/^0+/, "");
  return Boolean(rollDigits && needleDigits && rollDigits.includes(needleDigits));
}

export function registrationMatchesClass(
  className: string,
  classChoice: string,
  customClass: string,
): boolean {
  if (classChoice === "all") return true;
  const wanted =
    classChoice === "custom" ? classNumberFromCustom(customClass) : Number(classChoice);
  if (!wanted) return false;
  return storedClassNumber(className) === wanted;
}

const ROMAN_CLASSES = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"];

function storedClassNumber(raw: string): number | null {
  const stripped = raw.trim().toUpperCase().replace(/^CLASS[\s_-]*/, "");
  const numberMatch = stripped.match(/^(\d{1,2})/);
  if (numberMatch) {
    const classNumber = Number(numberMatch[1]);
    return classNumber >= 1 && classNumber <= 12 ? classNumber : null;
  }
  const letters = stripped.replace(/[^A-Z]/g, "");
  const romanIndex = ROMAN_CLASSES.indexOf(letters);
  return romanIndex >= 0 ? romanIndex + 1 : null;
}

export function ExamRegistrationFilters({
  searchTerm,
  setSearchTerm,
  classChoice,
  setClassChoice,
  customClass,
  setCustomClass,
  dateRange,
  onDateRangeChange,
  onExport,
  exporting = false,
}: ExamRegistrationFiltersProps) {
  const [showCalendarModal, setShowCalendarModal] = useState(false);
  const [viewDate, setViewDate] = useState(() => startOfDay(new Date()));
  const [draftStart, setDraftStart] = useState<Date | null>(null);
  const [draftEnd, setDraftEnd] = useState<Date | null>(null);
  const customClassInvalid =
    classChoice === "custom" && customClass.trim().length > 0 && classNumberFromCustom(customClass) === null;

  const openCalendar = () => {
    setDraftStart(dateRange?.start ?? null);
    setDraftEnd(dateRange?.end ?? null);
    setViewDate(startOfDay(dateRange?.start ?? new Date()));
    setShowCalendarModal(true);
  };

  const monthLabel = viewDate.toLocaleDateString("en-IN", { month: "long", year: "numeric" });
  const firstWeekday = new Date(viewDate.getFullYear(), viewDate.getMonth(), 1).getDay();
  const daysInMonth = new Date(viewDate.getFullYear(), viewDate.getMonth() + 1, 0).getDate();
  const days = useMemo(
    () => Array.from({ length: daysInMonth }, (_, index) => index + 1),
    [daysInMonth],
  );

  const selectDay = (day: number) => {
    const picked = new Date(viewDate.getFullYear(), viewDate.getMonth(), day);
    if (!draftStart || (draftStart && draftEnd)) {
      setDraftStart(picked);
      setDraftEnd(null);
      return;
    }
    if (picked.getTime() < draftStart.getTime()) {
      setDraftEnd(draftStart);
      setDraftStart(picked);
      return;
    }
    setDraftEnd(picked);
  };

  const applyDateRange = () => {
    if (!draftStart) {
      onDateRangeChange(null);
    } else {
      onDateRangeChange({ start: draftStart, end: draftEnd ?? draftStart });
    }
    setShowCalendarModal(false);
  };

  const clearDateRange = (event: React.MouseEvent) => {
    event.stopPropagation();
    setDraftStart(null);
    setDraftEnd(null);
    onDateRangeChange(null);
  };

  const rangeLabel = dateRange
    ? sameDay(dateRange.start, dateRange.end)
      ? formatDay(dateRange.start)
      : `${formatDay(dateRange.start)} - ${formatDay(dateRange.end)}`
    : "Select Date Range";

  return (
    <>
      <div className="bg-white rounded-3xl p-4 sm:p-5 border border-slate-200/80 shadow-sm flex flex-col md:flex-row items-center justify-between gap-4 font-sans">
        <div className="relative w-full md:w-80">
          <Search className="w-5 h-5 text-slate-400 absolute left-4 top-1/2 -translate-y-1/2 stroke-[2] pointer-events-none" />
          <input
            type="search"
            aria-label="Search by student name or roll number"
            placeholder="Search by student name or roll number"
            value={searchTerm}
            onChange={(event) => setSearchTerm(event.target.value)}
            className="w-full bg-white border border-slate-200 text-sm font-normal text-slate-800 placeholder:text-slate-400 pl-11 pr-4 py-3 rounded-full focus:outline-none focus:ring-2 focus:ring-purple-500/20 focus:border-purple-300"
          />
        </div>

        <div className="flex flex-wrap items-center gap-3 w-full md:w-auto justify-end">
          <div className="flex items-center gap-2">
            <div className="relative">
              <select
                aria-label="Class"
                value={classChoice}
                onChange={(event) => setClassChoice(event.target.value)}
                className="appearance-none bg-slate-50 border border-slate-200 text-sm font-medium text-slate-700 py-3 pl-4 pr-10 rounded-full cursor-pointer focus:outline-none"
              >
                <option value="all">All Classes</option>
                {CLASS_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
                <option value="custom">Custom</option>
              </select>
              <ChevronDown className="w-4 h-4 text-slate-500 absolute right-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            </div>
            {classChoice === "custom" && (
              <input
                aria-label="Custom class"
                value={customClass}
                onChange={(event) => setCustomClass(event.target.value)}
                placeholder="e.g. 8"
                className={`w-20 bg-white border rounded-full px-3 py-3 text-sm font-medium text-slate-900 focus:outline-none focus:ring-2 focus:ring-purple-500/20 ${
                  customClassInvalid ? "border-rose-300" : "border-slate-200"
                }`}
              />
            )}
          </div>

          <button
            type="button"
            onClick={openCalendar}
            className={`inline-flex items-center space-x-2 border text-sm font-semibold px-4 py-3 rounded-full transition-all cursor-pointer ${
              dateRange
                ? "bg-purple-100/80 border-purple-300 text-purple-900"
                : "bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100"
            }`}
          >
            <CalendarIcon className="w-4 h-4 text-purple-600" />
            <span>{rangeLabel}</span>
            {dateRange && (
              <X
                onClick={clearDateRange}
                className="w-4 h-4 text-purple-700 hover:bg-purple-200 rounded-full p-0.5 ml-1"
              />
            )}
          </button>

          <button
            type="button"
            onClick={onExport}
            disabled={exporting}
            className="inline-flex items-center space-x-2 bg-[#6332ec] hover:bg-purple-800 text-white font-semibold text-sm px-6 py-3 rounded-full shadow-md transition-all cursor-pointer disabled:opacity-70 disabled:cursor-wait"
          >
            <Download className="w-4 h-4 stroke-[2]" />
            <span>{exporting ? "Exporting..." : "Export"}</span>
          </button>
        </div>
      </div>

      {showCalendarModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4 font-sans">
          <div className="bg-white rounded-3xl max-w-md w-full p-6 shadow-2xl border border-slate-100 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <CalendarIcon className="w-5 h-5 text-[#6332ec]" />
                <h3 className="text-lg font-black text-slate-900">Select Date Range</h3>
              </div>
              <button
                onClick={() => setShowCalendarModal(false)}
                className="p-1 text-slate-400 hover:text-slate-600 rounded-full"
                aria-label="Close date range"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="flex items-center justify-center gap-4 py-1.5 px-3 bg-slate-50 rounded-2xl text-xs font-black">
              <span className="flex items-center gap-1.5 text-emerald-700">
                <span className="w-3 h-3 rounded-full bg-emerald-500 inline-block" /> Start date
              </span>
              <span className="flex items-center gap-1.5 text-red-600">
                <span className="w-3 h-3 rounded-full bg-red-500 inline-block" /> End date
              </span>
            </div>

            <div className="flex items-center justify-between px-2 pt-1">
              <button
                type="button"
                aria-label="Previous month"
                onClick={() => setViewDate(new Date(viewDate.getFullYear(), viewDate.getMonth() - 1, 1))}
                className="p-1 rounded-lg border border-slate-200"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <span className="font-extrabold text-slate-900 text-sm">{monthLabel}</span>
              <button
                type="button"
                aria-label="Next month"
                onClick={() => setViewDate(new Date(viewDate.getFullYear(), viewDate.getMonth() + 1, 1))}
                className="p-1 rounded-lg border border-slate-200"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-7 gap-1 text-center text-xs font-bold pt-1">
              {["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"].map((day) => (
                <span key={day} className="text-slate-400 py-1">
                  {day}
                </span>
              ))}
              {Array.from({ length: firstWeekday }, (_, index) => (
                <span key={`pad-${index}`} />
              ))}
              {days.map((day) => {
                const date = new Date(viewDate.getFullYear(), viewDate.getMonth(), day);
                const isStart = draftStart ? sameDay(date, draftStart) : false;
                const isEnd = draftEnd ? sameDay(date, draftEnd) : false;
                const inRange =
                  draftStart &&
                  draftEnd &&
                  date.getTime() > draftStart.getTime() &&
                  date.getTime() < draftEnd.getTime();
                return (
                  <button
                    key={day}
                    type="button"
                    onClick={() => selectDay(day)}
                    className={`h-9 w-full rounded-xl font-black flex items-center justify-center cursor-pointer ${
                      isStart
                        ? "bg-emerald-500 text-white shadow-md ring-2 ring-emerald-300"
                        : isEnd
                          ? "bg-red-500 text-white shadow-md ring-2 ring-red-300"
                          : inRange
                            ? "bg-purple-100 text-purple-900"
                            : "text-slate-700 hover:bg-slate-100"
                    }`}
                  >
                    {day}
                  </button>
                );
              })}
            </div>

            <div className="p-3 bg-slate-50 rounded-2xl border border-slate-200 text-xs font-bold flex items-center justify-between">
              <span className="text-emerald-700">
                Start: <strong className="text-slate-900">{draftStart ? formatDay(draftStart) : "None"}</strong>
              </span>
              <span className="text-red-600">
                End: <strong className="text-slate-900">{draftEnd ? formatDay(draftEnd) : "None"}</strong>
              </span>
            </div>

            <div className="flex items-center justify-end gap-3 pt-2 border-t border-slate-100">
              <button
                type="button"
                onClick={() => setShowCalendarModal(false)}
                className="px-4 py-2 rounded-xl border border-slate-200 text-slate-600 font-bold text-sm"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={applyDateRange}
                className="px-5 py-2 rounded-xl bg-[#6332ec] text-white font-bold text-sm flex items-center gap-1.5 shadow-md"
              >
                <Check className="w-4 h-4" />
                <span>Apply Range</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
