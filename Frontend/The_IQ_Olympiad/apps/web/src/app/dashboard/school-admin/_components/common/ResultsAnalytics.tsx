"use client";

import { useState } from "react";
import { ClassResultStat, ResultsSummary } from "./classStats";

interface ResultsAnalyticsProps {
  summary: ResultsSummary;
  classes: ClassResultStat[];
  selectedClass: string;
}

export function ResultsAnalytics({ summary, classes, selectedClass }: ResultsAnalyticsProps) {
  const [hovered, setHovered] = useState<number | null>(null);
  const activeIndex =
    hovered ?? classes.findIndex((row) => String(row.classNumber) === selectedClass);
  const active = activeIndex >= 0 ? classes[activeIndex] : undefined;

  const width = 560;
  const height = 250;
  const pad = { left: 36, right: 12, top: 18, bottom: 34 };
  const plotWidth = width - pad.left - pad.right;
  const plotHeight = height - pad.top - pad.bottom;
  const ticks = [0, 50, 100];

  const points = classes.map((row, index) => {
    const x = pad.left + (classes.length === 1 ? plotWidth / 2 : (index / (classes.length - 1)) * plotWidth);
    const y = pad.top + plotHeight - (row.averageScore / 100) * plotHeight;
    return { x, y, row };
  });

  const line = points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.x} ${point.y}`).join(" ");
  const area =
    points.length > 0
      ? `${line} L ${points[points.length - 1].x} ${pad.top + plotHeight} L ${points[0].x} ${pad.top + plotHeight} Z`
      : "";

  return (
    <div className="bg-white rounded-2xl p-5 sm:p-6 border border-slate-200/80 shadow-sm h-full flex flex-col">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-[#0F172A] text-xl font-extrabold">Results</h2>
          <p className="text-xs font-semibold text-slate-500 mt-1">
            Average score and pass rate by class. A pass is 40% or higher.
          </p>
        </div>
        <div className="rounded-2xl bg-purple-50 px-3.5 py-2 text-right shrink-0">
          <p className="text-[10px] font-extrabold uppercase tracking-wider text-purple-600">Average</p>
          <p className="text-2xl font-black text-purple-950 tabular-nums leading-none mt-1">
            {summary.averageScore}%
          </p>
        </div>
      </div>

      <div className="mt-4 grid grid-cols-3 gap-2">
        <div className="rounded-xl bg-slate-50 px-3 py-2">
          <p className="text-[10px] font-extrabold uppercase tracking-wider text-slate-400">Appeared</p>
          <p className="text-sm font-black text-slate-900 mt-0.5 tabular-nums">{summary.appeared.toLocaleString()}</p>
        </div>
        <div className="rounded-xl bg-emerald-50 px-3 py-2">
          <p className="text-[10px] font-extrabold uppercase tracking-wider text-emerald-600">Qualified</p>
          <p className="text-sm font-black text-emerald-950 mt-0.5 tabular-nums">{summary.qualified.toLocaleString()}</p>
        </div>
        <div className="rounded-xl bg-amber-50 px-3 py-2">
          <p className="text-[10px] font-extrabold uppercase tracking-wider text-amber-600">Pass rate</p>
          <p className="text-sm font-black text-amber-950 mt-0.5 tabular-nums">{summary.passRate}%</p>
        </div>
      </div>

      <div className="mt-3 flex items-center gap-4 text-[11px] font-extrabold text-slate-500">
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-1.5 rounded-full bg-[#6332ec]" /> Average score
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-1.5 rounded-full bg-emerald-500" /> Pass rate
        </span>
      </div>

      <div className="relative mt-1 flex-1">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-auto" role="img" aria-label="Results by class">
          <defs>
            <linearGradient id="resultsArea" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#6332ec" stopOpacity="0.35" />
              <stop offset="100%" stopColor="#6332ec" stopOpacity="0.02" />
            </linearGradient>
          </defs>
          {ticks.map((tick) => {
            const y = pad.top + plotHeight - (tick / 100) * plotHeight;
            return (
              <g key={tick}>
                <line x1={pad.left} x2={width - pad.right} y1={y} y2={y} stroke="#e2e8f0" strokeDasharray="4 4" />
                <text x={pad.left - 8} y={y + 4} textAnchor="end" className="fill-slate-400" fontSize="11" fontWeight="700">
                  {tick}
                </text>
              </g>
            );
          })}
          {area && <path d={area} fill="url(#resultsArea)" />}
          {points.length > 1 && (
            <path
              d={points
                .map((point, index) => {
                  const y = pad.top + plotHeight - (point.row.passRate / 100) * plotHeight;
                  return `${index === 0 ? "M" : "L"} ${point.x} ${y}`;
                })
                .join(" ")}
              fill="none"
              stroke="#10b981"
              strokeWidth="2.5"
              strokeDasharray="5 4"
              strokeLinejoin="round"
            />
          )}
          {line && (
            <path d={line} fill="none" stroke="#6332ec" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" />
          )}
          {points.map((point, index) => {
            const isSelected = String(point.row.classNumber) === selectedClass;
            const isHot = index === hovered;
            return (
              <g
                key={point.row.classNumber}
                className="cursor-pointer"
                onMouseEnter={() => setHovered(index)}
                onMouseLeave={() => setHovered(null)}
              >
                <rect
                  x={point.x - 18}
                  y={pad.top}
                  width="36"
                  height={plotHeight}
                  fill="transparent"
                />
                <circle
                  cx={point.x}
                  cy={point.y}
                  r={isSelected || isHot ? 6 : 4}
                  fill={isSelected || isHot ? "#6332ec" : "#ffffff"}
                  stroke="#6332ec"
                  strokeWidth="2.5"
                />
                <text
                  x={point.x}
                  y={height - 10}
                  textAnchor="middle"
                  className="fill-slate-500"
                  fontSize="11"
                  fontWeight="800"
                >
                  {point.row.label}
                </text>
              </g>
            );
          })}
        </svg>
        {active && (
          <div className="pointer-events-none absolute left-1/2 -translate-x-1/2 top-0 rounded-xl bg-slate-900 text-white px-3 py-1.5 text-xs font-bold shadow-lg">
            {active.label} Class · avg {active.averageScore}% · pass {active.passRate}%
            <span className="text-slate-300 font-semibold">
              {" "}
              · {active.appeared} appeared
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
