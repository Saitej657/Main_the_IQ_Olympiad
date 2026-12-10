"use client";

import { ChevronDown } from "lucide-react";

export function MeritAppearedByExamDonutChart() {
  const examData: { name: string; count: number; percent: string; color: string }[] = [];

  return (
    <div className="bg-white rounded-3xl p-5 border border-slate-200/80 shadow-sm flex flex-col justify-between">
      {/* Header */}
      <div className="flex items-center justify-between mb-2">
        <h3 className="font-bold text-slate-900 text-body">Appeared by Exam</h3>
        <div className="relative">
          <select className="appearance-none bg-slate-50 border border-slate-200 text-caption font-bold text-slate-700 py-1.5 pl-3 pr-7 rounded-full cursor-pointer focus:outline-none">
            <option>All Exams</option>
            <option>NSO</option>
            <option>IMO</option>
          </select>
          <ChevronDown className="w-3.5 h-3.5 text-slate-500 absolute right-2 top-1/2 -translate-y-1/2 pointer-events-none" />
        </div>
      </div>

      {/* Donut & Legend */}
      <div className="flex items-center space-x-4 my-auto py-2">
        {/* SVG Donut */}
        <div className="relative w-36 h-36 shrink-0 flex items-center justify-center">
          <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90 transform">
            <circle cx="50" cy="50" r="38" stroke="#E2E8F0" strokeWidth="12" fill="transparent" />
          </svg>

          {/* Center Text */}
          <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
            <span className="text-xl font-extrabold text-slate-900 leading-tight">0</span>
            <span className="text-[9px] font-bold text-slate-400 max-w-[70px] leading-snug">Total Appeared</span>
          </div>
        </div>

        {/* Legend */}
        <div className="space-y-2 text-micro flex-1">
          {examData.map((item, idx) => (
            <div key={idx} className="flex items-center justify-between">
              <div className="flex items-center space-x-1.5 truncate max-w-[120px]">
                <span className={`w-2.5 h-2.5 rounded-full ${item.color} shrink-0`} />
                <span className="font-semibold text-slate-700 truncate">{item.name}</span>
              </div>
              <span className="font-extrabold text-slate-900 tabular-nums ml-1">
                {item.count} <span className="text-[10px] text-slate-400 font-normal">({item.percent})</span>
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
