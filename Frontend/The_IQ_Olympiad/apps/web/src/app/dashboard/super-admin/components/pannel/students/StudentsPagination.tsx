"use client";

import React from "react";
import { ChevronLeft, ChevronRight, ChevronDown } from "lucide-react";

interface StudentsPaginationProps {
  selectedCard: string | null;
  totalCount?: number;
}

export function StudentsPagination({
  selectedCard,
  totalCount = 0,
}: StudentsPaginationProps) {
  const isActiveView = selectedCard === "active";
  const isTotalView = selectedCard === "total";

  const label = isActiveView
    ? "active students"
    : isTotalView
    ? "registered students"
    : selectedCard === "inactive"
    ? "inactive students"
    : "schools";

  const showingText =
    totalCount === 0
      ? `Showing 0 of 0 ${label}`
      : `Showing 1 to ${totalCount} of ${totalCount} ${label}`;

  return (
    <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-2">
      <p className="text-xs sm:text-sm font-bold text-[#3B1EAE]">
        {showingText}
      </p>

      <div className="flex items-center gap-2">
        <button
          type="button"
          className="w-8 h-8 rounded-lg border border-slate-200 text-slate-400 flex items-center justify-center hover:bg-slate-50 disabled:opacity-50 cursor-not-allowed"
          disabled
        >
          <ChevronLeft className="w-4 h-4" />
        </button>
        <button
          type="button"
          className="w-8 h-8 rounded-lg bg-[#3B1EAE] text-white text-xs sm:text-sm font-black flex items-center justify-center shadow-xs"
        >
          1
        </button>
        <button
          type="button"
          className="w-8 h-8 rounded-lg border border-slate-200 text-slate-400 flex items-center justify-center hover:bg-slate-50 disabled:opacity-50 cursor-not-allowed"
          disabled
        >
          <ChevronRight className="w-4 h-4" />
        </button>
        <div className="relative inline-flex items-center ml-2">
          <select className="appearance-none bg-white border border-slate-200 rounded-xl px-3 py-1.5 pr-7 text-xs sm:text-sm font-bold text-slate-700 cursor-pointer focus:outline-none hover:border-slate-300">
            <option value="10">10 / page</option>
            <option value="25">25 / page</option>
            <option value="50">50 / page</option>
          </select>
          <ChevronDown className="w-3.5 h-3.5 text-slate-400 absolute right-2 pointer-events-none" />
        </div>
      </div>
    </div>
  );
}
