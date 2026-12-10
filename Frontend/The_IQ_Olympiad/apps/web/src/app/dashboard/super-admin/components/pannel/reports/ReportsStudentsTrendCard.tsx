"use client";

import React, { useState } from "react";
import { ChevronDown } from "lucide-react";

export default function ReportsStudentsTrendCard() {
  const [timeframe, setTimeframe] = useState("Monthly");

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-2xs space-y-4 font-sans h-full flex flex-col justify-between">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-extrabold text-slate-900 tracking-tight flex items-center gap-1.5">
            <span>Students Trend</span>
            <span className="text-purple-600 font-bold text-xs">(Registration & Participation)</span>
          </h3>
        </div>

        <div className="relative">
          <select
            value={timeframe}
            onChange={(e) => setTimeframe(e.target.value)}
            className="appearance-none bg-white border border-slate-200 text-slate-700 text-xs font-bold rounded-xl px-3 py-1.5 pr-8 focus:outline-none cursor-pointer shadow-2xs"
          >
            <option value="Monthly">Monthly</option>
            <option value="Quarterly">Quarterly</option>
            <option value="Yearly">Yearly</option>
          </select>
          <ChevronDown className="w-3.5 h-3.5 text-slate-400 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
        </div>
      </div>

      {/* Legend */}
      <div className="flex items-center gap-5 text-xs font-bold text-slate-600">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-purple-600" />
          <span>Registered</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
          <span>Participated</span>
        </div>
      </div>

      {/* Empty State */}
      <div className="w-full h-48 flex items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/50">
        <p className="text-xs font-medium text-slate-400">No trend data available</p>
      </div>
    </div>
  );
}
