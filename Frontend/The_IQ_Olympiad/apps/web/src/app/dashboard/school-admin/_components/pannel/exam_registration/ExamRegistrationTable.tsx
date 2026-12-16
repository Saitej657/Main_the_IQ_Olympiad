"use client";

import React, { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { ExamFilterChoice, ExamRegistrationRecord, examColumnLabel, sectionColumnLabel } from "./types";

const PAGE_SIZE = 10;

function pageNumbers(current: number, total: number): Array<number | "gap"> {
  if (total <= 7) return Array.from({ length: Math.max(total, 1) }, (_, index) => index + 1);

  const wanted = new Set<number>([1, total]);
  for (let page = current - 1; page <= current + 1; page += 1) {
    if (page >= 1 && page <= total) wanted.add(page);
  }
  if (current <= 3) {
    wanted.add(2);
    wanted.add(3);
    wanted.add(4);
  }
  if (current >= total - 2) {
    wanted.add(total - 3);
    wanted.add(total - 2);
    wanted.add(total - 1);
  }

  const sorted = [...wanted].filter((page) => page >= 1 && page <= total).sort((left, right) => left - right);
  const items: Array<number | "gap"> = [];
  sorted.forEach((page, index) => {
    if (index > 0 && page - sorted[index - 1] > 1) items.push("gap");
    items.push(page);
  });
  return items;
}

interface ExamRegistrationTableProps {
  registrations: ExamRegistrationRecord[];
  examChoice: ExamFilterChoice;
  customExam: string;
  currentPage: number;
  setCurrentPage: React.Dispatch<React.SetStateAction<number>>;
  emptyMessage?: string;
}

export function ExamRegistrationTable({
  registrations,
  examChoice,
  customExam,
  currentPage,
  setCurrentPage,
  emptyMessage = "No registrations for the selected filters.",
}: ExamRegistrationTableProps) {
  const pageCount = Math.ceil(registrations.length / PAGE_SIZE);
  const totalPages = Math.max(pageCount, 1);
  const page = Math.min(Math.max(currentPage, 1), totalPages);
  const startIndex = (page - 1) * PAGE_SIZE;
  const pageRows = registrations.slice(startIndex, startIndex + PAGE_SIZE);
  const rangeStart = registrations.length === 0 ? 0 : startIndex + 1;
  const rangeEnd = startIndex + pageRows.length;
  const [pageDraft, setPageDraft] = useState(pageCount === 0 ? "" : String(page));

  useEffect(() => {
    if (pageCount > 0 && currentPage !== page) setCurrentPage(page);
  }, [currentPage, page, pageCount, setCurrentPage]);

  useEffect(() => {
    setPageDraft(pageCount === 0 ? "" : String(page));
  }, [page, pageCount]);

  const goToPage = (nextPage: number) => {
    if (pageCount === 0) return;
    setCurrentPage(Math.min(Math.max(nextPage, 1), pageCount));
  };

  const commitPageDraft = () => {
    if (pageCount === 0) return;
    const parsed = Number(pageDraft);
    if (!Number.isInteger(parsed) || parsed < 1) {
      setPageDraft(String(page));
      return;
    }
    goToPage(parsed);
  };

  return (
    <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm overflow-hidden transition-all duration-300">
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-slate-200 text-xs sm:text-sm font-semibold text-slate-500 uppercase tracking-wider bg-slate-50/70">
              <th className="py-4.5 px-6">S.No</th>
              <th className="py-4.5 px-6">Student name</th>
              <th className="py-4.5 px-4">Roll number</th>
              <th className="py-4.5 px-4">Class</th>
              <th className="py-4.5 px-4">Section</th>
              <th className="py-4.5 px-4">Exam</th>
              <th className="py-4.5 px-4">Registered on</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 font-normal text-slate-700">
            {registrations.length === 0 && (
              <tr>
                <td colSpan={7} className="px-6 py-12 text-center text-sm sm:text-base font-medium text-slate-500">
                  {emptyMessage}
                </td>
              </tr>
            )}
            {pageRows.map((item, index) => (
              <tr key={item.id} className="hover:bg-slate-50/80 transition-colors">
                <td className="py-4.5 px-6 font-semibold text-slate-500 text-sm sm:text-base tabular-nums">
                  {startIndex + index + 1}
                </td>
                {/* Student Name with Avatar */}
                <td className="py-4.5 px-6">
                  <div className="flex items-center space-x-3.5">
                    {item.avatarUrl ? (
                      <img
                        src={item.avatarUrl}
                        alt={item.studentName}
                        className="w-10 h-10 rounded-full object-cover shadow-xs border border-slate-200 shrink-0"
                      />
                    ) : (
                      <div className={`w-10 h-10 rounded-full ${item.avatarBg} flex items-center justify-center font-semibold text-xs shrink-0 border border-slate-200/60`}>
                        {item.studentName.slice(0, 2).toUpperCase()}
                      </div>
                    )}
                    <span className="font-semibold text-slate-900 text-sm sm:text-base">{item.studentName}</span>
                  </div>
                </td>

                {/* Student ID Column */}
                <td className="py-4.5 px-4 font-semibold text-purple-700 text-sm sm:text-base tabular-nums">
                  {item.studentId}
                </td>

                {/* Class */}
                <td className="py-4.5 px-4 font-normal text-slate-700 text-sm sm:text-base">{item.className}</td>

                <td className="py-4.5 px-4 font-normal text-slate-700 text-sm sm:text-base">
                  {sectionColumnLabel(item.section)}
                </td>

                {/* Exam Name */}
                <td className="py-4.5 px-4 font-medium text-slate-900 text-sm sm:text-base">
                  {examColumnLabel(item.examName, item.examSubject, examChoice, customExam) || "—"}
                </td>

                {/* Registration Date */}
                <td className="py-4.5 px-4 text-slate-500 text-sm sm:text-base font-normal">{item.registrationDate}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* TABLE PAGINATION FOOTER */}
      <div className="p-4.5 border-t border-slate-100 flex flex-col sm:flex-row items-center justify-between gap-4 text-sm sm:text-base font-normal text-slate-500">
        <div>
          Showing {rangeStart} to {rangeEnd} of{" "}
          <span className="font-semibold text-purple-700">
            {registrations.length.toLocaleString()}
          </span>{" "}
          registrations
          <span className="text-slate-400"> · {PAGE_SIZE} per page</span>
        </div>

        <div className="flex items-center space-x-1.5">
          <button
            type="button"
            aria-label="Previous page"
            disabled={page <= 1}
            onClick={() => goToPage(page - 1)}
            className="w-9 h-9 rounded-xl border border-slate-200 flex items-center justify-center text-slate-500 hover:bg-slate-50 cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          {pageNumbers(page, registrations.length === 0 ? 1 : totalPages).map((item, index) =>
            item === "gap" ? (
              <span key={`gap-${index}`} className="px-1.5 text-slate-400 font-medium">
                ...
              </span>
            ) : (
              <button
                key={item}
                type="button"
                aria-label={`Page ${item}`}
                aria-current={item === page ? "page" : undefined}
                onClick={() => goToPage(item)}
                className={`w-9 h-9 rounded-xl font-semibold text-sm sm:text-base flex items-center justify-center cursor-pointer ${
                  item === page ? "bg-[#6332ec] text-white shadow-xs" : "text-slate-600 hover:bg-slate-50"
                }`}
              >
                {item}
              </button>
            ),
          )}
          <button
            type="button"
            aria-label="Next page"
            disabled={page >= totalPages}
            onClick={() => goToPage(page + 1)}
            className="w-9 h-9 rounded-xl border border-slate-200 flex items-center justify-center text-slate-500 hover:bg-slate-50 cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
          <label className="inline-flex items-center gap-2 pl-2 text-sm font-medium text-slate-600">
            <span>Page</span>
            <input
              aria-label="Page number"
              inputMode="numeric"
              value={pageDraft}
              disabled={pageCount === 0}
              onChange={(event) => setPageDraft(event.target.value.replace(/\D/g, ""))}
              onBlur={commitPageDraft}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  event.preventDefault();
                  commitPageDraft();
                }
              }}
              className="w-14 rounded-xl border border-slate-200 bg-white px-2 py-1.5 text-center text-sm font-semibold text-slate-900 tabular-nums focus:outline-none focus:ring-2 focus:ring-purple-500/20 disabled:bg-slate-50 disabled:text-slate-400"
            />
            <span>
              of <span className="font-semibold text-purple-700">{pageCount}</span>
            </span>
          </label>
        </div>
      </div>
    </div>
  );
}
