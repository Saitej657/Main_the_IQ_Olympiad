"use client";

import React, { useState } from "react";
import { ChevronDown } from "lucide-react";

export function OverviewChartCard() {
  const [chartFilter, setChartFilter] = useState("This Week");

  return (
    <div className="lg:col-span-2 bg-white rounded-2xl p-6 border border-slate-200/80 shadow-2xs flex flex-col justify-between">
      <div className="flex items-center justify-between">
        <h3 className="text-lg sm:text-xl font-bold text-slate-900 tracking-tight">Overview</h3>
        <div className="relative inline-flex items-center">
          <select
            value={chartFilter}
            onChange={(e) => setChartFilter(e.target.value)}
            className="appearance-none bg-slate-50 border border-slate-200 rounded-lg px-3 py-1.5 pr-7 text-xs sm:text-sm font-bold text-slate-700 cursor-pointer focus:outline-none"
          >
            <option value="This Week">This Week</option>
            <option value="This Month">This Month</option>
            <option value="This Year">This Year</option>
          </select>
          <ChevronDown className="w-3.5 h-3.5 text-slate-500 absolute right-2 pointer-events-none" />
        </div>
      </div>

      {/* Color Legend Indicators */}
      <div className="flex items-center justify-center gap-6 mt-4 text-xs sm:text-sm font-bold text-slate-700 flex-wrap">
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-md bg-purple-600 inline-block" />
          <span>Schools</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-md bg-emerald-500 inline-block" />
          <span>Students</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-md bg-pink-500 inline-block" />
          <span>Active Exams</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-md bg-blue-500 inline-block" />
          <span>Upcoming Exams</span>
        </div>
      </div>

      {/* Chart Empty State */}
      <div className="mt-6 relative w-full h-56 flex items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/50">
        <p className="text-sm font-medium text-slate-400">No overview data available</p>
      </div>
    </div>
  );
}
