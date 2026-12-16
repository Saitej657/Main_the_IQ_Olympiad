"use client";

import React, { useMemo, useState, useEffect, Suspense } from "react";
import { ExamFilterChoice, ExamRegistrationRecord, examColumnLabel, examMatchesSelection, sectionColumnLabel } from "./types";
import { initialExamRegistrations } from "./mockData";
import { ExamRegistrationStats } from "./ExamRegistrationStats";
import { ExamRegistrationFilters, parseRegistrationDate, registrationInDateRange, registrationMatchesClass, registrationMatchesSearch, registrationMatchesYear, type RegistrationDateRange } from "./ExamRegistrationFilters";
import { ExamRegistrationTable } from "./ExamRegistrationTable";
import { useDashboardFilters } from "../../common/DashboardFilters";
import { academicYearOfDate, isAcademicYear } from "@/lib/academicYear";
import { getSchoolAdminDashboard, listSchoolAdminExams, listSchoolAdminRegistrations } from "@/lib/api/services/school-admin.service";
import { downloadExamRegistrationWorkbook } from "./exportExamRegistrations";

interface ListedExam {
  name: string;
  subject: string;
  academicYear: string;
  examDate: string;
  regStartDate: string;
}

function ExamRegistrationContent() {
  const { academicYear, yearChoice } = useDashboardFilters();
  const [searchTerm, setSearchTerm] = useState("");
  const [examChoice, setExamChoice] = useState<ExamFilterChoice>("all");
  const [customExam, setCustomExam] = useState("");
  const [classChoice, setClassChoice] = useState("all");
  const [customClass, setCustomClass] = useState("");
  const [dateRange, setDateRange] = useState<RegistrationDateRange | null>(null);
  const [currentPage, setCurrentPage] = useState(1);

  const [registrationsList, setRegistrationsList] = useState<ExamRegistrationRecord[]>(
    initialExamRegistrations
  );
  const [schoolExams, setSchoolExams] = useState<ListedExam[]>([]);
  const [schoolName, setSchoolName] = useState("");
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      listSchoolAdminRegistrations(controller.signal),
      listSchoolAdminExams(controller.signal),
      getSchoolAdminDashboard(controller.signal).catch(() => null),
    ])
      .then(([registrations, exams, dashboard]) => {
        if (dashboard?.school?.schoolName) {
          setSchoolName(dashboard.school.schoolName);
        }
        setRegistrationsList(
          registrations.registrations.map((r) => ({
            id: String(r.id ?? ""),
            studentId: String(r.studentId ?? ""),
            studentName: String(r.studentName ?? ""),
            className: String(r.className ?? ""),
            section: String(r.section ?? ""),
            examName: String(r.examName ?? ""),
            examSubject: String(r.examSubject ?? ""),
            schedule: String(r.schedule ?? ""),
            registrationDate: String(r.registrationDate ?? ""),
            academicYear: String(r.academicYear ?? ""),
            status: (r.status as ExamRegistrationRecord["status"]) || "Registered",
            avatarBg: String(r.avatarBg ?? "bg-blue-100 text-blue-700"),
          }))
        );
        setSchoolExams(
          exams.map((exam) => ({
            name: String(exam.examName ?? ""),
            subject: String(exam.subject ?? ""),
            academicYear: "",
            examDate: String(exam.examDate ?? ""),
            regStartDate: String(exam.regStartDate ?? ""),
          }))
        );
      })
      .catch(() => {
        // Keep empty state on failure
      });
    return () => controller.abort();
  }, []);

  const searchQuery = searchTerm.trim();
  const filteredRegistrations = registrationsList.filter((item) => {
    const matchesSearch = registrationMatchesSearch(item.studentName, item.studentId, searchQuery);
    const matchesExam =
      examMatchesSelection(item.examName, item.examSubject, examChoice, customExam) &&
      (searchQuery.length > 0 || item.examName.trim().length > 0);
    const matchesClass = registrationMatchesClass(item.className, classChoice, customClass);
    const matchesDate = registrationInDateRange(item.registrationDate, dateRange);
    const matchesYear = registrationMatchesYear(
      item.academicYear,
      item.registrationDate,
      academicYear,
      yearChoice,
    );

    return matchesSearch && matchesExam && matchesClass && matchesDate && matchesYear;
  });

  useEffect(() => {
    setCurrentPage(1);
  }, [searchTerm, examChoice, customExam, classChoice, customClass, dateRange, academicYear, yearChoice]);

  const handleExport = () => {
    if (exporting) return;
    const rows = filteredRegistrations.map((item) => {
      const section = sectionColumnLabel(item.section);
      return {
        studentName: item.studentName,
        rollNumber: item.studentId,
        className: item.className,
        section: section === "—" ? "" : section,
        exam: examColumnLabel(item.examName, item.examSubject, examChoice, customExam),
        registeredOn: item.registrationDate,
      };
    });
    setExporting(true);
    setExportError("");
    void downloadExamRegistrationWorkbook({
      schoolName,
      academicYear,
      rows,
    })
      .catch((error: unknown) => {
        setExportError(error instanceof Error ? error.message : "The Excel file could not be downloaded");
      })
      .finally(() => {
        setExporting(false);
      });
  };

  const examCatalog = useMemo(() => {
    const byName = new Map<string, ListedExam>();
    for (const exam of schoolExams) {
      const key = exam.name.trim().toLowerCase();
      if (key) byName.set(key, exam);
    }
    for (const registration of registrationsList) {
      const key = registration.examName.trim().toLowerCase();
      if (!key || byName.has(key)) continue;
      byName.set(key, {
        name: registration.examName,
        subject: registration.examSubject,
        academicYear: registration.academicYear,
        examDate: "",
        regStartDate: "",
      });
    }
    return [...byName.values()];
  }, [schoolExams, registrationsList]);

  const examInSelectedYear = (exam: ListedExam) => {
    if (yearChoice === "custom" && !academicYear) return false;
    if (!academicYear) return true;
    if (isAcademicYear(exam.academicYear)) return exam.academicYear === academicYear;
    const dates = [exam.examDate, exam.regStartDate]
      .map((value) => parseRegistrationDate(value))
      .filter((value): value is Date => value !== null);
    if (!dates.length) return true;
    return dates.some((date) => academicYearOfDate(date) === academicYear);
  };

  const matchingExams = examCatalog.filter(
    (exam) =>
      examMatchesSelection(exam.name, exam.subject, examChoice, customExam) &&
      examInSelectedYear(exam),
  );
  const examLabel =
    examChoice === "all"
      ? "All exams"
      : examChoice === "cognitive"
        ? "Cognitive abilities"
        : examChoice === "math"
          ? "Mathematics"
          : examChoice === "science"
            ? "Science"
            : customExam.trim() || "Type an exam name";

  return (
    <div className="space-y-6 w-full font-sans text-slate-900">
      <ExamRegistrationStats
        totalRegistrationsCount={filteredRegistrations.length}
        examCount={matchingExams.length}
        examChoice={examChoice}
        onExamChoiceChange={setExamChoice}
        customExam={customExam}
        onCustomExamChange={setCustomExam}
        examSubtitle={examLabel}
        registrationSubtitle={
          yearChoice === "custom" && !academicYear
            ? "Enter a year like 2023-24"
            : examChoice === "all"
              ? `Students registered in ${academicYear}`
              : examLabel
        }
      />

      {/* Filter and Search Bar with Working Export */}
      <ExamRegistrationFilters
        searchTerm={searchTerm}
        setSearchTerm={setSearchTerm}
        classChoice={classChoice}
        setClassChoice={setClassChoice}
        customClass={customClass}
        setCustomClass={setCustomClass}
        dateRange={dateRange}
        onDateRangeChange={setDateRange}
        onExport={handleExport}
        exporting={exporting}
      />
      {exportError && (
        <p className="text-sm font-medium text-rose-600" role="alert">
          {exportError}
        </p>
      )}

      <ExamRegistrationTable
        registrations={filteredRegistrations}
        examChoice={examChoice}
        customExam={customExam}
        currentPage={currentPage}
        setCurrentPage={setCurrentPage}
        emptyMessage={
          searchQuery
            ? "No students match that name or roll number for the current filters."
            : "No registrations for the selected filters."
        }
      />
    </div>
  );
}

export function ExamRegistrationPanel() {
  return (
    <Suspense fallback={<div className="p-4 text-slate-500 font-semibold">Loading registrations...</div>}>
      <ExamRegistrationContent />
    </Suspense>
  );
}

export default ExamRegistrationPanel;
