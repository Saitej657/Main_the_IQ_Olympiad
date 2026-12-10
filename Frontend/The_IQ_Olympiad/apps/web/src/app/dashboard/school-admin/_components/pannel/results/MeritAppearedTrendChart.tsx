"use client";

import { ChevronDown, Info } from "lucide-react";

export function MeritAppearedTrendChart() {
  return (
    <div className="bg-white rounded-3xl p-5 border border-slate-200/80 shadow-sm flex flex-col justify-between">
      {/* Header */}
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center space-x-1.5">
          <h3 className="font-bold text-slate-900 text-body">Appeared Students Trend</h3>
          <Info className="w-3.5 h-3.5 text-slate-400 cursor-pointer hover:text-slate-600 transition-colors" />
        </div>
        <div className="relative">
          <select className="appearance-none bg-slate-50 border border-slate-200 text-caption font-bold text-slate-700 py-1.5 pl-3 pr-7 rounded-full cursor-pointer focus:outline-none">
            <option>All Exams</option>
            <option>NSO</option>
            <option>IMO</option>
          </select>
          <ChevronDown className="w-3.5 h-3.5 text-slate-500 absolute right-2 top-1/2 -translate-y-1/2 pointer-events-none" />
        </div>
      </div>

      {/* SVG Line Chart */}
      <div className="relative w-full h-48">
        <svg viewBox="0 0 400 160" className="w-full h-full overflow-visible">
          {/* Background Grid Lines */}
          <line x1="40" y1="20" x2="390" y2="20" stroke="#F1F5F9" strokeWidth="1" />
          <line x1="40" y1="50" x2="390" y2="50" stroke="#F1F5F9" strokeWidth="1" />
          <line x1="40" y1="80" x2="390" y2="80" stroke="#F1F5F9" strokeWidth="1" />
          <line x1="40" y1="110" x2="390" y2="110" stroke="#F1F5F9" strokeWidth="1" />
          <line x1="40" y1="140" x2="390" y2="140" stroke="#F1F5F9" strokeWidth="1" />

          {/* Y-Axis Labels */}
          <text x="5" y="24" className="text-[9px] fill-slate-400 font-medium">2K</text>
          <text x="5" y="54" className="text-[9px] fill-slate-400 font-medium">1.5K</text>
          <text x="5" y="84" className="text-[9px] fill-slate-400 font-medium">1K</text>
          <text x="5" y="114" className="text-[9px] fill-slate-400 font-medium">500</text>
          <text x="5" y="144" className="text-[9px] fill-slate-400 font-medium">0</text>

          {/* Empty Chart State */}
          <text x="215" y="85" textAnchor="middle" className="text-[11px] fill-slate-400 font-semibold">No data available</text>
        </svg>
      </div>

      {/* Footer Legend */}
      <div className="mt-2 pt-2 border-t border-slate-100 flex flex-col items-center">
        <div className="flex items-center space-x-1.5 text-caption font-semibold text-slate-500 mb-1">
          <span className="w-2.5 h-2.5 rounded-full bg-[#6B46C1]" />
          <span>Appeared Students</span>
        </div>
        <div className="flex items-center justify-between w-full text-[11px] font-medium text-slate-400 pl-6 pr-2">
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
