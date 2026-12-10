"use client";

import React from "react";

export default function ReportsStudentsByClassTop6Card() {
  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-2xs space-y-4 font-sans h-full flex flex-col justify-between">
      {/* Header */}
      <div>
        <h3 className="text-base font-extrabold text-slate-900 tracking-tight flex items-center gap-1.5">
          <span>Students by Class</span>
          <span className="text-purple-600 font-bold text-xs">(Top 6)</span>
        </h3>
      </div>

      {/* Empty State */}
      <div className="w-full h-56 flex items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/50">
        <p className="text-xs font-medium text-slate-400">No class distribution data available</p>
      </div>
    </div>
  );
}
