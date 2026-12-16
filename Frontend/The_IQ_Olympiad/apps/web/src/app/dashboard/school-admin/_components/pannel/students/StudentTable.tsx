"use client";

import React from "react";
import { Edit2, Trash2, ChevronLeft, ChevronRight, ChevronDown } from "lucide-react";
import { StudentRecord, ActiveCardType } from "./types";

interface StudentTableProps {
  students: StudentRecord[];
  activeCard: ActiveCardType;
  itemsPerPage: number;
  setItemsPerPage: (num: number) => void;
  currentPage: number;
  setCurrentPage: React.Dispatch<React.SetStateAction<number>>;
  onEditStudent: (student: StudentRecord) => void;
  onDeleteStudent: (student: StudentRecord) => void;
}

function getVisiblePages(currentPage: number, totalPages: number): Array<number | "ellipsis"> {
  if (totalPages <= 5) {
    return Array.from({ length: totalPages }, (_, i) => i + 1);
  }
  if (currentPage <= 3) {
    return [1, 2, 3, 4, "ellipsis", totalPages];
  }
  if (currentPage >= totalPages - 2) {
    return [1, "ellipsis", totalPages - 3, totalPages - 2, totalPages - 1, totalPages];
  }
  return [1, "ellipsis", currentPage - 1, currentPage, currentPage + 1, "ellipsis", totalPages];
}

export function StudentTable({
  students,
  activeCard,
  itemsPerPage,
  setItemsPerPage,
  currentPage,
  setCurrentPage,
  onEditStudent,
  onDeleteStudent,
}: StudentTableProps) {
  const totalCount = students.length;
  const totalPages = Math.max(1, Math.ceil(totalCount / itemsPerPage));
  const safePage = Math.min(Math.max(1, currentPage), totalPages);
  const startIndex = (safePage - 1) * itemsPerPage;
  const paginatedStudents = students.slice(startIndex, startIndex + itemsPerPage);
  const showingFrom = totalCount === 0 ? 0 : startIndex + 1;
  const showingTo = Math.min(startIndex + itemsPerPage, totalCount);
  const visiblePages = getVisiblePages(safePage, totalPages);

  return (
    <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm overflow-hidden transition-all duration-300">
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-slate-100 text-xs sm:text-sm font-semibold text-slate-500 uppercase tracking-wider">
              <th className="py-4.5 px-6">STUDENT NAME</th>
              <th className="py-4.5 px-4">ADMISSION NO.</th>
              <th className="py-4.5 px-4">ROLL NUMBER</th>
              <th className="py-4.5 px-4">CLASS</th>
              <th className="py-4.5 px-4">SECTION</th>
              <th className="py-4.5 px-4">PHONE</th>
              <th className="py-4.5 px-4">EMAIL</th>
              <th className="py-4.5 px-4">SCORE</th>
              <th className="py-4.5 px-4">STATUS</th>
              <th className="py-4.5 px-6 text-right">ACTION</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 font-normal text-slate-700">
            {paginatedStudents.length === 0 ? (
              <tr>
                <td colSpan={10} className="py-10 px-6 text-center text-sm text-slate-400 font-medium">
                  No students found
                </td>
              </tr>
            ) : (
              paginatedStudents.map((student) => (
              <tr key={student.id} className="hover:bg-slate-50/80 transition-colors">
                <td className="py-4.5 px-6">
                  <div className="flex items-center space-x-3.5">
                    {student.avatarUrl?.trim() ? (
                      <img
                        src={student.avatarUrl}
                        alt={student.name}
                        className="w-10 h-10 rounded-full object-cover shadow-xs border border-slate-200 shrink-0"
                      />
                    ) : (
                      <div
                        className={`w-10 h-10 rounded-full flex items-center justify-center font-bold text-xs shadow-xs border border-slate-200 shrink-0 ${student.avatarBg || "bg-[#E8F0FE] text-[#1A73E8]"}`}
                      >
                        {student.initials || "ST"}
                      </div>
                    )}
                    <span className="font-semibold text-slate-900 text-sm sm:text-base">{student.name}</span>
                  </div>
                </td>
                <td className="py-4.5 px-4 font-normal text-slate-700 text-sm sm:text-base">{student.admissionNo}</td>
                <td className="py-4.5 px-4 font-normal text-slate-700 text-sm sm:text-base tabular-nums">{student.rollNumber}</td>
                <td className="py-4.5 px-4 font-normal text-slate-600 text-sm sm:text-base">{student.className}</td>
                <td className="py-4.5 px-4 font-normal text-slate-600 text-sm sm:text-base">{student.section}</td>
                <td className="py-4.5 px-4 font-normal text-slate-700 text-sm sm:text-base tabular-nums">{student.phone}</td>
                <td className="py-4.5 px-4 font-normal text-slate-500 text-sm sm:text-base">{student.email}</td>
                <td className="py-4.5 px-4">
                  {student.score !== null && student.score !== undefined && student.totalMarks ? (
                    <span className="inline-flex items-center px-3 py-1 rounded-full text-xs sm:text-sm font-bold bg-violet-100/80 text-violet-700 tabular-nums">
                      {student.score} / {student.totalMarks}
                    </span>
                  ) : (
                    <span className="text-xs sm:text-sm text-slate-400 font-medium">
                      Not Attempted
                    </span>
                  )}
                </td>
                <td className="py-4.5 px-4">
                  <span className="inline-flex items-center px-3.5 py-1 rounded-full text-xs sm:text-sm font-medium bg-emerald-100/80 text-emerald-700">
                    {student.status}
                  </span>
                </td>
                <td className="py-4.5 px-6 text-right">
                  <div className="flex items-center justify-end space-x-2">
                    <button
                      type="button"
                      onClick={() => onEditStudent(student)}
                      className="p-2 text-purple-600 hover:text-purple-900 hover:bg-purple-50 rounded-xl transition-colors cursor-pointer"
                      title="Edit Student"
                    >
                      <Edit2 className="w-4 h-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => onDeleteStudent(student)}
                      className="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-xl transition-colors cursor-pointer"
                      title="Delete Student"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </td>
              </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* TABLE PAGINATION FOOTER */}
      <div className="p-4.5 border-t border-slate-100 flex flex-col sm:flex-row items-center justify-between gap-4 text-sm sm:text-base font-normal text-slate-500">
        <div>
          Showing {showingFrom} to {showingTo} of{" "}
          <span className="font-semibold text-purple-700">
            {totalCount.toLocaleString()}
          </span>{" "}
          {activeCard === "registered"
            ? `registered ${totalCount === 1 ? "student" : "students"} (Alphabetical order)`
            : totalCount === 1
            ? "student"
            : "students"}
        </div>

        <div className="flex items-center space-x-3">
          <div className="flex items-center space-x-1.5">
            <button
              type="button"
              disabled={safePage <= 1}
              onClick={() => setCurrentPage(Math.max(1, safePage - 1))}
              className="w-9 h-9 rounded-xl border border-slate-200 flex items-center justify-center text-slate-500 hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
              aria-label="Previous page"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>

            {visiblePages.map((page, idx) =>
              page === "ellipsis" ? (
                <span key={`ellipsis-${idx}`} className="px-1.5 text-slate-400 font-medium">
                  ...
                </span>
              ) : (
                <button
                  key={page}
                  type="button"
                  onClick={() => setCurrentPage(page)}
                  className={`w-9 h-9 rounded-xl font-semibold text-sm sm:text-base flex items-center justify-center cursor-pointer ${
                    safePage === page
                      ? "bg-[#6332ec] text-white shadow-xs"
                      : "text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  {page}
                </button>
              )
            )}

            <button
              type="button"
              disabled={safePage >= totalPages}
              onClick={() => setCurrentPage(Math.min(totalPages, safePage + 1))}
              className="w-9 h-9 rounded-xl border border-slate-200 flex items-center justify-center text-slate-500 hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
              aria-label="Next page"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>

          <div className="relative">
            <select
              value={itemsPerPage}
              onChange={(e) => {
                setItemsPerPage(Number(e.target.value));
                setCurrentPage(1);
              }}
              className="appearance-none bg-slate-50 border border-slate-200 text-sm font-semibold text-slate-700 py-2 pl-3.5 pr-8 rounded-xl cursor-pointer focus:outline-none"
            >
              <option value={10}>10 / page</option>
              <option value={20}>20 / page</option>
              <option value={50}>50 / page</option>
            </select>
            <ChevronDown className="w-4 h-4 text-slate-500 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
          </div>
        </div>
      </div>
    </div>
  );
}
