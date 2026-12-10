"use client";

import { ChevronDown } from "lucide-react";

export function QualifiedStudentsTrendChart() {
  return (
    <div className="bg-white rounded-3xl p-6 border border-slate-200/80 shadow-2xs flex flex-col justify-between h-full font-sans">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg sm:text-xl font-black text-slate-900 tracking-tight font-sans">Qualified Students Trend</h3>
        <div className="relative">
          <select className="appearance-none bg-slate-50 border border-slate-200 text-xs sm:text-sm font-extrabold text-slate-700 py-2 pl-3.5 pr-8 rounded-full cursor-pointer focus:outline-none font-sans">
            <option>All Exams</option>
            <option>NSO</option>
            <option>IMO</option>
            <option>Cyber</option>
          </select>
          <ChevronDown className="w-4 h-4 text-slate-500 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
        </div>
      </div>

      {/* SVG Line Chart */}
      <div className="relative w-full h-48 my-auto">
        <svg viewBox="0 0 400 160" className="w-full h-full overflow-visible font-sans">
          {/* Background Grid Lines */}
          <line x1="40" y1="20" x2="390" y2="20" stroke="#F1F5F9" strokeWidth="1" />
          <line x1="40" y1="50" x2="390" y2="50" stroke="#F1F5F9" strokeWidth="1" />
          <line x1="40" y1="80" x2="390" y2="80" stroke="#F1F5F9" strokeWidth="1" />
          <line x1="40" y1="110" x2="390" y2="110" stroke="#F1F5F9" strokeWidth="1" />
          <line x1="40" y1="140" x2="390" y2="140" stroke="#F1F5F9" strokeWidth="1" />

          {/* Y-Axis Labels */}
          <text x="5" y="24" className="text-[11px] fill-slate-500 font-bold font-sans">1,500</text>
          <text x="5" y="54" className="text-[11px] fill-slate-500 font-bold font-sans">1,150</text>
          <text x="5" y="84" className="text-[11px] fill-slate-500 font-bold font-sans">800</text>
          <text x="5" y="114" className="text-[11px] fill-slate-500 font-bold font-sans">450</text>
          <text x="5" y="144" className="text-[11px] fill-slate-500 font-bold font-sans">0</text>

          {/* Empty Chart State */}
          <text x="215" y="85" textAnchor="middle" className="text-[11px] fill-slate-400 font-semibold font-sans">No data available</text>
        </svg>
      </div>

      {/* Legend and X-Axis */}
      <div className="mt-3 pt-3 border-t border-slate-100 flex flex-col items-center space-y-2 font-sans">
        <div className="flex items-center space-x-2 text-xs sm:text-sm font-extrabold text-slate-800">
          <span className="w-3 h-3 rounded-full bg-emerald-600" />
          <span>Qualified Students</span>
        </div>
        <div className="flex items-center justify-between w-full text-xs font-bold text-slate-600 pl-6 pr-2">
          <span>Apr '25</span>
          <span>May '25</span>
          <span>Jun '25</span>
          <span>Jul '25</span>
          <span>Aug '25</span>
          <span>Sep '25</span>
        </div>
      </div>
    </div>
  );
}
