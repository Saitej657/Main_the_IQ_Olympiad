"use client";

import { useState } from "react";
import { RegisteredClassStat } from "./classStats";

interface RegisteredStudentsAnalyticsProps {
  totalRegistered: number;
  classes: RegisteredClassStat[];
  selectedClass: string;
  onSelectClass: (value: string) => void;
}

function niceMax(value: number): number {
  if (value <= 4) return 4;
  const power = Math.pow(10, Math.floor(Math.log10(value)));
  const normalized = value / power;
  const step = normalized <= 1 ? 1 : normalized <= 2 ? 2 : normalized <= 5 ? 5 : 10;
  return step * power;
}

export function RegisteredStudentsAnalytics({
  totalRegistered,
  classes,
  selectedClass,
  onSelectClass,
}: RegisteredStudentsAnalyticsProps) {
  const [hovered, setHovered] = useState<number | null>(null);
  const peak = Math.max(0, ...classes.map((row) => row.registeredStudents));
  const axisMax = niceMax(peak);
  const classTotal = classes.reduce((sum, row) => sum + row.registeredStudents, 0);
  const busiest = classes.reduce(
    (best, row) => (row.registeredStudents > best.registeredStudents ? row : best),
    classes[0]
  );
  const activeIndex = hovered ?? classes.findIndex((row) => String(row.classNumber) === selectedClass);
  const active = activeIndex >= 0 ? classes[activeIndex] : undefined;

  const width = 560;
  const height = 250;
  const pad = { left: 36, right: 10, top: 18, bottom: 34 };
  const plotWidth = width - pad.left - pad.right;
  const plotHeight = height - pad.top - pad.bottom;
  const slot = plotWidth / classes.length;
  const barWidth = Math.min(28, slot * 0.55);
  const ticks = [0, axisMax / 2, axisMax];

  return (
    <div className="bg-white rounded-2xl p-5 sm:p-6 border border-slate-200/80 shadow-sm h-full flex flex-col">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-[#0F172A] text-xl font-extrabold">Registered Students</h2>
          <p className="text-xs font-semibold text-slate-500 mt-1">
            Total registered students, split by class from 1st to 12th.
          </p>
        </div>
        <div className="rounded-2xl bg-emerald-50 px-3.5 py-2 text-right shrink-0">
          <p className="text-[10px] font-extrabold uppercase tracking-wider text-emerald-700">Total</p>
          <p className="text-2xl font-black text-emerald-950 tabular-nums leading-none mt-1">
            {totalRegistered.toLocaleString()}
          </p>
        </div>
      </div>

      <div className="mt-4 grid grid-cols-2 gap-2">
        <div className="rounded-xl bg-slate-50 px-3 py-2">
          <p className="text-[10px] font-extrabold uppercase tracking-wider text-slate-400">Busiest class</p>
          <p className="text-sm font-black text-slate-900 mt-0.5">
            {peak > 0 ? `${busiest.label} Class · ${busiest.registeredStudents}` : "No class data yet"}
          </p>
        </div>
        <div className="rounded-xl bg-purple-50 px-3 py-2">
          <p className="text-[10px] font-extrabold uppercase tracking-wider text-purple-500">
            {active ? active.label : "All"}
          </p>
          <p className="text-sm font-black text-purple-950 mt-0.5 tabular-nums">
            {(active ? active.registeredStudents : totalRegistered).toLocaleString()} students
          </p>
        </div>
      </div>

      <div className="relative mt-3 flex-1">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-auto" role="img" aria-label="Registered students by class">
          <defs>
            <linearGradient id="regBar" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#34d399" />
              <stop offset="100%" stopColor="#059669" />
            </linearGradient>
            <linearGradient id="regBarActive" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#a78bfa" />
              <stop offset="100%" stopColor="#6332ec" />
            </linearGradient>
          </defs>
          {ticks.map((tick) => {
            const y = pad.top + plotHeight - (tick / axisMax) * plotHeight;
            return (
              <g key={tick}>
                <line x1={pad.left} x2={width - pad.right} y1={y} y2={y} stroke="#e2e8f0" strokeDasharray="4 4" />
                <text x={pad.left - 8} y={y + 4} textAnchor="end" className="fill-slate-400" fontSize="11" fontWeight="700">
                  {tick}
                </text>
              </g>
            );
          })}
          {classes.map((row, index) => {
            const isSelected = String(row.classNumber) === selectedClass;
            const isHot = index === hovered;
            const barHeight = (row.registeredStudents / axisMax) * plotHeight;
            const x = pad.left + index * slot + (slot - barWidth) / 2;
            const y = pad.top + plotHeight - barHeight;
            return (
              <g
                key={row.classNumber}
                className="cursor-pointer"
                onMouseEnter={() => setHovered(index)}
                onMouseLeave={() => setHovered(null)}
                onClick={() => onSelectClass(isSelected ? "all" : String(row.classNumber))}
              >
                <rect
                  x={pad.left + index * slot}
                  y={pad.top}
                  width={slot}
                  height={plotHeight}
                  fill="transparent"
                />
                <rect
                  x={x}
                  y={barHeight > 0 ? y : pad.top + plotHeight - 3}
                  width={barWidth}
                  height={barHeight > 0 ? barHeight : 3}
                  rx="6"
                  fill={isSelected || isHot ? "url(#regBarActive)" : "url(#regBar)"}
                  opacity={row.registeredStudents === 0 ? 0.35 : 1}
                />
                <text
                  x={pad.left + index * slot + slot / 2}
                  y={height - 10}
                  textAnchor="middle"
                  className="fill-slate-500"
                  fontSize="11"
                  fontWeight="800"
                >
                  {row.label}
                </text>
              </g>
            );
          })}
        </svg>
        {active && (
          <div className="pointer-events-none absolute left-1/2 -translate-x-1/2 top-0 rounded-xl bg-slate-900 text-white px-3 py-1.5 text-xs font-bold shadow-lg">
            {active.label} Class · {active.registeredStudents.toLocaleString()}
            <span className="text-slate-300 font-semibold">
              {" "}
              · {classTotal > 0 ? Math.round((active.registeredStudents / classTotal) * 100) : 0}% of classed students
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
