"use client";

import React from "react";

export default function ReportsParticipationRateByClassCard() {
  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-2xs space-y-4 font-sans h-full flex flex-col justify-between">
      {/* Header */}
      <div>
        <h3 className="text-base font-extrabold text-slate-900 tracking-tight">
          Participation Rate by Class
        </h3>
      </div>

      {/* Empty State */}
      <div className="w-full h-56 flex items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/50">
        <p className="text-xs font-medium text-slate-400">No participation rate data available</p>
      </div>
    </div>
  );
}
