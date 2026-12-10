"use client";

import { ChevronDown } from "lucide-react";

export function ResultsTrendChart() {
  return (
    <div className="bg-white rounded-3xl p-5 border border-slate-200/80 shadow-sm flex flex-col justify-between">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-bold text-slate-900 text-body">Results Trend</h3>
        <div className="relative">
          <select className="appearance-none bg-slate-50 border border-slate-200 text-caption font-bold text-slate-700 py-1.5 pl-3 pr-7 rounded-full cursor-pointer focus:outline-none">
            <option>All Exams</option>
            <option>NSO</option>
            <option>IMO</option>
            <option>Cyber</option>
          </select>
          <ChevronDown className="w-3.5 h-3.5 text-slate-500 absolute right-2 top-1/2 -translate-y-1/2 pointer-events-none" />
        </div>
      </div>

      {/* SVG Line Chart */}
      <div className="relative w-full h-48">
        <svg viewBox="0 0 400 160" className="w-full h-full overflow-visible">
          {/* Background Grid Lines */}
          <line x1="30" y1="20" x2="390" y2="20" stroke="#F1F5F9" strokeWidth="1" />
          <line x1="30" y1="55" x2="390" y2="55" stroke="#F1F5F9" strokeWidth="1" />
          <line x1="30" y1="90" x2="390" y2="90" stroke="#F1F5F9" strokeWidth="1" />
          <line x1="30" y1="125" x2="390" y2="125" stroke="#F1F5F9" strokeWidth="1" />

          {/* Y-Axis Labels */}
          <text x="10" y="24" className="text-[10px] fill-slate-400 font-medium">100</text>
          <text x="10" y="59" className="text-[10px] fill-slate-400 font-medium">80</text>
          <text x="10" y="94" className="text-[10px] fill-slate-400 font-medium">60</text>
          <text x="10" y="129" className="text-[10px] fill-slate-400 font-medium">40</text>
          <text x="10" y="155" className="text-[10px] fill-slate-400 font-medium">0</text>

          {/* Empty Chart State */}
          <text x="210" y="90" textAnchor="middle" className="text-[11px] fill-slate-400 font-semibold">No data available</text>
        </svg>
      </div>

      {/* X-Axis Labels */}
      <div className="flex items-center justify-between text-[11px] font-medium text-slate-400 pl-8 pr-2 mt-2">
        <span>Apr '25</span>
        <span>May '25</span>
        <span>Jun '25</span>
        <span>Jul '25</span>
        <span>Aug '25</span>
        <span>Sep '25</span>
      </div>
    </div>
  );
}
