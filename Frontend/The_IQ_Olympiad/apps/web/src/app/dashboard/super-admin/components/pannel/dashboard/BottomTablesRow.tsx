"use client";

import React, { useEffect, useState } from "react";
import {
  listSuperAdminOlympiads,
  listSuperAdminSchools,
  type SuperAdminOlympiadRecord,
  type SuperAdminSchool,
} from "@/lib/api/services/super-admin.service";

interface BottomTablesRowProps {
  onSelectTab?: (tabId: string, filter?: string) => void;
}

export function BottomTablesRow({ onSelectTab }: BottomTablesRowProps) {
  const [schools, setSchools] = useState<SuperAdminSchool[]>([]);
  const [activeExams, setActiveExams] = useState<SuperAdminOlympiadRecord[]>([]);

  useEffect(() => {
    let active = true;
    Promise.all([listSuperAdminSchools(), listSuperAdminOlympiads()])
      .then(([schoolsData, olympiadsData]) => {
        if (!active) return;
        setSchools(schoolsData.slice(0, 5));
        setActiveExams(
          olympiadsData.filter((o) => o.status === "Active").slice(0, 5)
        );
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
      {/* Top Schools Table Card (5 Columns) */}
      <div className="lg:col-span-5 bg-white rounded-2xl p-6 border border-slate-200/80 shadow-2xs flex flex-col justify-between">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg sm:text-xl font-bold text-slate-900 tracking-tight">Top Schools</h3>
          <button
            type="button"
            onClick={() => onSelectTab?.("schools")}
            className="text-xs sm:text-sm font-bold text-[#3B1EAE] hover:text-purple-900 border border-slate-200 rounded-lg px-2.5 py-1 cursor-pointer transition-colors"
          >
            View all
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-100 text-xs font-extrabold text-slate-400 uppercase tracking-wider">
                <th className="py-2.5 pr-2 w-8">#</th>
                <th className="py-2.5 px-2">School Name</th>
                <th className="py-2.5 px-2 text-right">Students</th>
                <th className="py-2.5 pl-2 text-right">Exams</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs sm:text-sm font-semibold text-slate-700">
              {schools.length === 0 ? (
                <tr>
                  <td colSpan={4} className="py-8 text-center text-slate-400 font-medium">
                    No schools registered yet.
                  </td>
                </tr>
              ) : (
                schools.map((school, idx) => (
                  <tr key={school.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="py-3 pr-2">
                      <span className="w-5 h-5 rounded-md bg-purple-100 text-purple-700 font-bold text-xs flex items-center justify-center">
                        {idx + 1}
                      </span>
                    </td>
                    <td className="py-3 px-2 font-bold text-slate-900">{school.name}</td>
                    <td className="py-3 px-2 text-right font-bold text-slate-800">{school.students}</td>
                    <td className="py-3 pl-2 text-right font-bold text-slate-800">{school.exams}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Active Exams (Live Now) Table Card (7 Columns) */}
      <div className="lg:col-span-7 bg-white rounded-2xl p-6 border border-slate-200/80 shadow-2xs flex flex-col justify-between">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg sm:text-xl font-bold text-slate-900 tracking-tight">Active Exams (Live Now)</h3>
          <button
            type="button"
            onClick={() => onSelectTab?.("olympiads", "Active")}
            className="text-xs sm:text-sm font-bold text-[#3B1EAE] hover:text-purple-900 border border-slate-200 rounded-lg px-2.5 py-1 cursor-pointer transition-colors"
          >
            View all
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-100 text-xs font-extrabold text-slate-400 uppercase tracking-wider">
                <th className="py-2.5 pr-2 w-8">#</th>
                <th className="py-2.5 px-2">Exam Name</th>
                <th className="py-2.5 px-2">Code</th>
                <th className="py-2.5 px-2 text-right">Students</th>
                <th className="py-2.5 px-2">Start Time</th>
                <th className="py-2.5 pl-2 text-right">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs sm:text-sm font-semibold text-slate-700">
              {activeExams.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-slate-400 font-medium">
                    No active exams right now.
                  </td>
                </tr>
              ) : (
                activeExams.map((exam, idx) => (
                  <tr key={exam.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="py-3 pr-2">
                      <span className="w-5 h-5 rounded-md bg-purple-100 text-purple-700 font-bold text-xs flex items-center justify-center">
                        {idx + 1}
                      </span>
                    </td>
                    <td className="py-3 px-2 font-bold text-slate-900">{exam.name}</td>
                    <td className="py-3 px-2 text-slate-500 font-medium">{exam.code}</td>
                    <td className="py-3 px-2 text-right font-bold text-slate-800">{exam.registrations ?? 0}</td>
                    <td className="py-3 px-2 text-slate-500 font-medium">
                      {[exam.startDate, exam.startTime].filter(Boolean).join(", ") || "-"}
                    </td>
                    <td className="py-3 pl-2 text-right">
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-700 text-xs font-extrabold">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                        Live
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
