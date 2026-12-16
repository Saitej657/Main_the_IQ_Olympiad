"use client";

import React from "react";
import Link from "next/link";
import { Users, CheckSquare, Clock, Calendar, CheckCircle, ChevronDown } from "lucide-react";
import { StatMetric } from "../../_types/dashboard";

interface ClassFilterOption {
  value: string;
  label: string;
}

interface StatsSummaryProps {
  metrics: StatMetric[];
  registeredClassFilter?: {
    value: string;
    onChange: (value: string) => void;
    options: ClassFilterOption[];
    customValue: string;
    onCustomChange: (value: string) => void;
    customInvalid: boolean;
  };
}

const iconMap: Record<string, React.ComponentType<{ className?: string }>> = {
  users: Users,
  "check-square": CheckSquare,
  clock: Clock,
  calendar: Calendar,
  "check-circle": CheckCircle,
};

const routeMap: Record<string, string> = {
  "total-students": "/dashboard/school-admin/students",
  "registered-students": "/dashboard/school-admin/exam-registration",
  "exams-completed": "/dashboard/school-admin/exams?tab=completed",
};

export function StatsSummary({ metrics, registeredClassFilter }: StatsSummaryProps) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
      {metrics.map((metric) => {
        const Icon = iconMap[metric.iconName] || Users;
        const hasClassFilter = metric.id === "registered-students" && registeredClassFilter;

        let targetHref = routeMap[metric.id];
        if (!targetHref) {
          if (metric.label.toLowerCase().includes("total student")) {
            targetHref = "/dashboard/school-admin/students";
          } else if (metric.label.toLowerCase().includes("completed")) {
            targetHref = "/dashboard/school-admin/exams?tab=completed";
          } else if (metric.label.toLowerCase().includes("register")) {
            targetHref = "/dashboard/school-admin/exam-registration";
          } else if (metric.label.toLowerCase().includes("exam")) {
            targetHref = "/dashboard/school-admin/exams";
          }
        }

        if (hasClassFilter) {
          targetHref = undefined;
        }

        const cardElement = (
          <div
            className={`bg-white rounded-2xl p-5 border border-slate-200/80 shadow-sm transition-all duration-200 flex flex-col justify-between h-full ${
              targetHref
                ? "cursor-pointer hover:border-purple-500 hover:shadow-md hover:-translate-y-0.5 group"
                : "group"
            }`}
          >
            <div className="flex items-start justify-between gap-3 mb-3">
              <div className="flex items-center space-x-3 min-w-0">
                <div
                  className={`w-10 h-10 rounded-xl ${metric.iconBgColor} flex items-center justify-center shrink-0 group-hover:scale-105 transition-transform`}
                >
                  <Icon className={`w-5 h-5 ${metric.iconColor}`} />
                </div>
                <p className="text-caption font-extrabold text-slate-700 leading-tight group-hover:text-purple-700 transition-colors">
                  {metric.label}
                </p>
              </div>
              {hasClassFilter && (
                <div className="flex flex-col items-end gap-1 shrink-0">
                  <div className="relative">
                    <select
                      aria-label="Registered students by class"
                      value={registeredClassFilter.value}
                      onChange={(event) => registeredClassFilter.onChange(event.target.value)}
                      className="appearance-none bg-slate-50 border border-slate-200 text-xs font-bold text-slate-800 py-1.5 pl-3 pr-7 rounded-full cursor-pointer hover:border-purple-300 focus:outline-none focus:ring-2 focus:ring-purple-500/20"
                    >
                      <option value="all">All Classes</option>
                      {registeredClassFilter.options.map((option) => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                      <option value="custom">Custom</option>
                    </select>
                    <ChevronDown className="w-3.5 h-3.5 text-slate-500 absolute right-2 top-1/2 -translate-y-1/2 pointer-events-none" />
                  </div>
                  {registeredClassFilter.value === "custom" && (
                    <input
                      aria-label="Custom class"
                      value={registeredClassFilter.customValue}
                      onChange={(event) => registeredClassFilter.onCustomChange(event.target.value)}
                      placeholder="e.g. 8"
                      className={`w-20 bg-white border rounded-lg px-2 py-1 text-xs font-bold text-slate-900 focus:outline-none focus:ring-2 focus:ring-purple-500/20 ${
                        registeredClassFilter.customInvalid ? "border-rose-300" : "border-slate-200"
                      }`}
                    />
                  )}
                </div>
              )}
            </div>
            <div>
              <h2 className="text-stat font-black text-slate-900 tabular-nums">
                {metric.value}
              </h2>
              <p className="text-micro mt-1 text-slate-500 uppercase tracking-wider font-bold">
                {metric.subtitle}
              </p>
            </div>
          </div>
        );

        if (targetHref) {
          return (
            <Link key={metric.id} href={targetHref} className="block h-full">
              {cardElement}
            </Link>
          );
        }

        return <div key={metric.id} className="h-full">{cardElement}</div>;
      })}
    </div>
  );
}
