"use client";

import React, { useState } from "react";
import { Sigma, FlaskConical, Brain, ChevronDown } from "lucide-react";
import { SubjectMetric } from "../../_types/dashboard";
import {
  classNumberFromCustom,
  classOrdinal,
  ClassSubjectPerformance,
  SubjectPerformanceId,
} from "./classStats";

interface ClassPerformanceProps {
  metrics: SubjectMetric[];
  subjectPerformance: ClassSubjectPerformance[];
}

const iconMap: Record<string, React.ComponentType<{ className?: string }>> = {
  sigma: Sigma,
  flask: FlaskConical,
  brain: Brain,
};

const CLASS_OPTIONS = Array.from({ length: 12 }, (_, index) => `${classOrdinal(index + 1)} Class`);

const SUBJECT_IDS = new Set<SubjectPerformanceId>(["math", "science", "cognitive"]);

export function ClassPerformance({ metrics, subjectPerformance }: ClassPerformanceProps) {
  const [selectedClass, setSelectedClass] = useState(CLASS_OPTIONS[0]);
  const [customClass, setCustomClass] = useState("");
  const [isUpdating, setIsUpdating] = useState(false);
  const customClassNumber = classNumberFromCustom(customClass);
  const customClassInvalid = selectedClass === "custom" && customClass.trim().length > 0 && customClassNumber === null;

  const handleClassChange = (val: string) => {
    setIsUpdating(true);
    setSelectedClass(val);
    setTimeout(() => setIsUpdating(false), 250);
  };

  return (
    <div className="space-y-4">
      {/* Header with Title and Filters */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <h2 className="text-h2 text-slate-900 font-extrabold">
          Class & Subject Performance
        </h2>
        <div className="flex items-center space-x-3">
          <div className="flex items-center gap-2">
            <div className="relative">
              <select
                aria-label="Class"
                value={selectedClass}
                onChange={(e) => handleClassChange(e.target.value)}
                className="appearance-none bg-white border border-slate-200 text-body-sm font-black text-slate-900 py-2 pl-4 pr-8 rounded-xl cursor-pointer hover:border-purple-300 focus:outline-none shadow-2xs"
              >
                {CLASS_OPTIONS.map((label) => (
                  <option key={label} value={label}>
                    {label}
                  </option>
                ))}
                <option value="custom">Custom</option>
              </select>
              <ChevronDown className="w-4 h-4 text-slate-700 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none stroke-[2.5]" />
            </div>
            {selectedClass === "custom" && (
              <input
                aria-label="Custom class"
                value={customClass}
                onChange={(event) => {
                  setIsUpdating(true);
                  setCustomClass(event.target.value);
                  setTimeout(() => setIsUpdating(false), 250);
                }}
                placeholder="e.g. 8"
                className={`w-20 bg-white border rounded-xl px-3 py-2 text-sm font-black text-slate-900 focus:outline-none focus:ring-2 focus:ring-purple-500/20 ${
                  customClassInvalid ? "border-rose-300" : "border-slate-200"
                }`}
              />
            )}
          </div>
        </div>
      </div>

      {/* 3 Subject Performance Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {metrics.map((subject) => {
          const Icon = iconMap[subject.iconName] || Sigma;
          const classNumber =
            selectedClass === "custom"
              ? customClassNumber ?? 0
              : CLASS_OPTIONS.indexOf(selectedClass) + 1;
          const classRow = subjectPerformance.find((row) => row.classNumber === classNumber);
          const live =
            SUBJECT_IDS.has(subject.id as SubjectPerformanceId) && classRow
              ? classRow.subjects[subject.id as SubjectPerformanceId]
              : null;
          const currentData = live
            ? {
                avgScore: `${live.averageScore}%`,
                passRate: `${live.passRate}%`,
                studentCount: live.studentCount,
              }
            : {
                avgScore: subject.avgScore,
                passRate: subject.passRate,
                studentCount: subject.studentCount,
              };

          return (
            <div
              key={subject.id}
              className={`bg-white rounded-2xl p-5 border ${subject.borderColor} shadow-sm flex flex-col justify-between transition-all duration-300 hover:shadow-md`}
            >
              <div className="flex items-center space-x-3 mb-4">
                <div
                  className={`w-10 h-10 rounded-xl ${subject.iconBgColor} flex items-center justify-center shrink-0`}
                >
                  <Icon className={`w-5 h-5 ${subject.iconColor}`} />
                </div>
                <h3 className="text-h3 font-black text-slate-900 leading-tight min-w-0">
                  {subject.name}
                </h3>
              </div>

              {/* Dynamic Number Grid with smooth transition */}
              <div className="grid grid-cols-3 gap-2 text-left pt-3 border-t border-slate-100">
                <div>
                  <p className="text-micro font-extrabold text-slate-500">Average Score</p>
                  <p
                    className={`text-h3 font-black text-purple-900 mt-1 tabular-nums transition-all duration-300 ${
                      isUpdating ? "scale-95 opacity-50" : "scale-100 opacity-100"
                    }`}
                  >
                    {currentData.avgScore}
                  </p>
                </div>
                <div>
                  <p className="text-micro font-extrabold text-slate-500">Pass Rate</p>
                  <p
                    className={`text-h3 font-black text-purple-900 mt-1 tabular-nums transition-all duration-300 ${
                      isUpdating ? "scale-95 opacity-50" : "scale-100 opacity-100"
                    }`}
                  >
                    {currentData.passRate}
                  </p>
                </div>
                <div>
                  <p className="text-micro font-extrabold text-slate-500">Students</p>
                  <p
                    className={`text-h3 font-black text-purple-900 mt-1 tabular-nums transition-all duration-300 ${
                      isUpdating ? "scale-95 opacity-50" : "scale-100 opacity-100"
                    }`}
                  >
                    {currentData.studentCount}
                  </p>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
