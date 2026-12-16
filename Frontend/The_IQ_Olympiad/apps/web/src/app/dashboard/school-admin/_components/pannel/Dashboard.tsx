"use client";

import { useEffect, useMemo, useState } from "react";
import { StatsSummary } from "../common/StatsSummary";
import { ClassPerformance } from "../common/ClassPerformance";
import { RegisteredStudentsAnalytics } from "../common/RegisteredStudentsAnalytics";
import { ResultsAnalytics } from "../common/ResultsAnalytics";
import {
  classNumberFromCustom,
  emptyRegisteredByClass,
  emptyResultsByClass,
  emptyResultsSummary,
  emptySubjectPerformanceByClass,
  RegisteredClassStat,
  ClassResultStat,
  ResultsSummary,
  ClassSubjectPerformance,
} from "../common/classStats";
import { useDashboardFilters } from "../common/DashboardFilters";
import {
  mockStatMetrics,
  mockSubjectMetrics,
} from "../../_data/mockData";
import { getSchoolAdminDashboard } from "@/lib/api/services/school-admin.service";

export function DashboardPanel() {
  const [totalStudents, setTotalStudents] = useState(0);
  const [registeredStudents, setRegisteredStudents] = useState(0);
  const [registeredPercentage, setRegisteredPercentage] = useState(0);
  const [completedExamsCount, setCompletedExamsCount] = useState(0);
  const [registeredByClass, setRegisteredByClass] = useState<RegisteredClassStat[]>(
    emptyRegisteredByClass()
  );
  const [resultsByClass, setResultsByClass] = useState<ClassResultStat[]>(emptyResultsByClass());
  const [resultsSummary, setResultsSummary] = useState<ResultsSummary>(emptyResultsSummary);
  const [subjectPerformance, setSubjectPerformance] = useState<ClassSubjectPerformance[]>(
    emptySubjectPerformanceByClass()
  );
  const [classChoice, setClassChoice] = useState("all");
  const [customClass, setCustomClass] = useState("");
  const { academicYear, yearChoice } = useDashboardFilters();
  const customClassNumber = classNumberFromCustom(customClass);
  const resolvedClass =
    classChoice === "all"
      ? "all"
      : classChoice === "custom"
        ? customClassNumber
          ? String(customClassNumber)
          : ""
        : classChoice;

  useEffect(() => {
    if (!academicYear) {
      setTotalStudents(0);
      setRegisteredStudents(0);
      setRegisteredPercentage(0);
      setCompletedExamsCount(0);
      setRegisteredByClass(emptyRegisteredByClass());
      setResultsByClass(emptyResultsByClass());
      setResultsSummary(emptyResultsSummary);
      setSubjectPerformance(emptySubjectPerformanceByClass());
      return;
    }

    const controller = new AbortController();
    getSchoolAdminDashboard(controller.signal, academicYear)
      .then((data) => {
        setTotalStudents(data.stats.totalStudents);
        setRegisteredStudents(data.stats.registeredStudents);
        setRegisteredPercentage(data.stats.registeredPercentage);
        setCompletedExamsCount(data.stats.completedExamsCount);
        setRegisteredByClass(
          data.registeredByClass?.length ? data.registeredByClass : emptyRegisteredByClass()
        );
        setResultsByClass(
          data.resultsByClass?.length ? data.resultsByClass : emptyResultsByClass()
        );
        setResultsSummary(data.resultsSummary ?? emptyResultsSummary);
        setSubjectPerformance(
          data.subjectPerformanceByClass?.length
            ? data.subjectPerformanceByClass
            : emptySubjectPerformanceByClass()
        );
      })
      .catch(() => {
        // Keep zeroed defaults if request fails
      });

    return () => controller.abort();
  }, [academicYear]);

  const selectedClassRow = registeredByClass.find(
    (row) => String(row.classNumber) === resolvedClass
  );
  const displayedRegistered =
    classChoice === "custom" && !customClassNumber
      ? 0
      : selectedClassRow
        ? selectedClassRow.registeredStudents
        : registeredStudents;
  const registeredSubtitle =
    classChoice === "custom" && !customClassNumber
      ? customClass.trim()
        ? "Enter a class from 1 to 12"
        : "Type a class"
      : selectedClassRow
        ? `${selectedClassRow.label} class only`
        : `${registeredPercentage}% registered`;

  const statMetrics = useMemo(
    () => [
      {
        ...mockStatMetrics[0],
        value: totalStudents.toLocaleString(),
      },
      {
        ...mockStatMetrics[1],
        value: displayedRegistered.toLocaleString(),
        subtitle: yearChoice === "custom" && !academicYear
          ? "Enter a year like 2023-24"
          : registeredSubtitle,
      },
      {
        ...mockStatMetrics[2],
        value: completedExamsCount.toLocaleString(),
      },
    ],
    [
      totalStudents,
      displayedRegistered,
      selectedClassRow,
      registeredPercentage,
      registeredSubtitle,
      yearChoice,
      academicYear,
      completedExamsCount,
    ]
  );

  return (
    <div className="space-y-6 w-full">
      {/* 1. Top Stat Metrics Row */}
      <section>
        <StatsSummary
          metrics={statMetrics}
          registeredClassFilter={{
            value: classChoice,
            onChange: setClassChoice,
            customValue: customClass,
            onCustomChange: setCustomClass,
            customInvalid: classChoice === "custom" && customClass.trim().length > 0 && !customClassNumber,
            options: registeredByClass.map((row) => ({
              value: String(row.classNumber),
              label: `${row.label} Class`,
            })),
          }}
        />
      </section>

      <section>
        <ClassPerformance
          metrics={mockSubjectMetrics}
          subjectPerformance={subjectPerformance}
        />
      </section>

      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-stretch">
        <RegisteredStudentsAnalytics
          totalRegistered={registeredStudents}
          classes={registeredByClass}
          selectedClass={resolvedClass}
          onSelectClass={(value) => {
            setClassChoice(value);
            if (value === "all") setCustomClass("");
          }}
        />
        <ResultsAnalytics
          summary={resultsSummary}
          classes={resultsByClass}
          selectedClass={resolvedClass}
        />
      </section>
    </div>
  );
}

export default DashboardPanel;
