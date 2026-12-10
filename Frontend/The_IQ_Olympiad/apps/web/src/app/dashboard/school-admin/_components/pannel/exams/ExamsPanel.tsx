"use client";

import React, { useState, useEffect, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { ActiveCardType, ExamRecord, CompletedExamRecord } from "./types";
import { initialExamsList, initialCompletedExamsList } from "./mockData";
import { ExamStatsCards } from "./ExamStatsCards";
import { ExamFilterBar } from "./ExamFilterBar";
import { ExamTable } from "./ExamTable";
import { CompletedExamsTable } from "./CompletedExamsTable";
import { AddExamForm } from "../add_exam/AddExamForm";
import {
  createSchoolAdminExam,
  listSchoolAdminExams,
  type SchoolAdminExamPayload,
} from "@/lib/api/services/school-admin.service";

function ExamsContent() {
  const searchParams = useSearchParams();
  const tabParam = searchParams.get("tab") || searchParams.get("status");

  const [activeCard, setActiveCard] = useState<ActiveCardType>(
    tabParam === "upcoming"
      ? "upcoming"
      : tabParam === "completed"
      ? "completed"
      : "all"
  );

  useEffect(() => {
    if (tabParam === "upcoming") {
      setActiveCard("upcoming");
    } else if (tabParam === "completed") {
      setActiveCard("completed");
    }
  }, [tabParam]);

  const [searchTerm, setSearchTerm] = useState("");
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage, setItemsPerPage] = useState(10);
  const [isAddingExam, setIsAddingExam] = useState(false);

  const [examsList, setExamsList] = useState<ExamRecord[]>(initialExamsList);
  const [completedExamsList, setCompletedExamsList] = useState<CompletedExamRecord[]>(
    initialCompletedExamsList
  );

  useEffect(() => {
    const controller = new AbortController();
    listSchoolAdminExams(controller.signal)
      .then((rows) => {
        const activeOrUpcoming: ExamRecord[] = [];
        const completed: CompletedExamRecord[] = [];

        for (const row of rows) {
          const status = String(row.status ?? "Open");
          if (status === "Completed") {
            completed.push({
              id: String(row.id ?? ""),
              badgeText: String(row.examCode ?? "EX").slice(0, 4).toUpperCase(),
              badgeBg: "bg-[#6B46C1] text-white",
              examName: String(row.examName ?? ""),
              subtitle: String(row.subject ?? row.examPattern ?? ""),
              code: String(row.examCode ?? ""),
              classes: String(row.classes ?? "-"),
              category: String(row.subject ?? "General"),
              categoryBg: "bg-purple-100/80 text-purple-700",
              examDate: String(row.examDate ?? "-"),
              schedule: String(row.schedule ?? "-"),
              duration: String(row.duration ?? "-"),
              completedOn: String(row.examDate ?? "-"),
              totalParticipants: Number.parseInt(String(row.maxParticipants ?? "0"), 10) || 0,
              status: "Completed",
            });
          } else {
            activeOrUpcoming.push({
              id: String(row.id ?? ""),
              examName: String(row.examName ?? ""),
              examCode: String(row.examCode ?? ""),
              classes: String(row.classes ?? "-"),
              examDate: String(row.examDate ?? "-"),
              schedule: String(row.schedule ?? "-"),
              duration: String(row.duration ?? "-"),
              registrationEnds: String(row.registrationEnds ?? row.regEndDate ?? "-"),
              daysLeft: String(row.daysLeft ?? "Open"),
              status: status === "Upcoming" ? "Upcoming" : "Open",
            });
          }
        }

        setExamsList(activeOrUpcoming);
        setCompletedExamsList(completed);
      })
      .catch(() => {
        // Keep empty state on failure
      });

    return () => controller.abort();
  }, []);

  // Intercept top back button when filling Add Exam form
  useEffect(() => {
    const handleBackClick = (e: Event) => {
      if (isAddingExam) {
        e.preventDefault();
        setIsAddingExam(false);
      }
    };

    window.addEventListener("school-admin-back-click", handleBackClick);
    return () => window.removeEventListener("school-admin-back-click", handleBackClick);
  }, [isAddingExam]);

  const handleAddNewExam = async (
    newExam: ExamRecord,
    fullPayload?: SchoolAdminExamPayload
  ) => {
    try {
      const saved = await createSchoolAdminExam(
        fullPayload ?? {
          examName: newExam.examName,
          examCode: newExam.examCode,
          classes: newExam.classes,
          examDate: newExam.examDate,
          schedule: newExam.schedule,
          duration: newExam.duration,
          registrationEnds: newExam.registrationEnds,
          status: newExam.status,
        }
      );

      const savedRecord: ExamRecord = {
        id: String(saved.id ?? newExam.id),
        examName: String(saved.examName ?? newExam.examName),
        examCode: String(saved.examCode ?? newExam.examCode),
        classes: String(saved.classes ?? newExam.classes) || "-",
        examDate: String(saved.examDate ?? newExam.examDate) || "-",
        schedule: String(saved.schedule ?? newExam.schedule) || "-",
        duration: String(saved.duration ?? newExam.duration) || "-",
        registrationEnds:
          String(saved.registrationEnds ?? newExam.registrationEnds) || "-",
        daysLeft: String(saved.daysLeft ?? "Open"),
        status: String(saved.status) === "Upcoming" ? "Upcoming" : "Open",
      };

      setExamsList((prev) => [savedRecord, ...prev]);
      setIsAddingExam(false);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to save exam";
      alert(msg);
    }
  };

  const filteredExams = examsList.filter((item) => {
    const matchesSearch =
      item.examName.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.examCode.toLowerCase().includes(searchTerm.toLowerCase());

    if (activeCard === "active") return matchesSearch && item.status === "Open";
    if (activeCard === "upcoming") return matchesSearch && item.status === "Upcoming";

    return matchesSearch;
  });

  const filteredCompletedExams = completedExamsList.filter((item) => {
    return (
      item.examName.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.code.toLowerCase().includes(searchTerm.toLowerCase())
    );
  });

  if (isAddingExam) {
    return (
      <AddExamForm
        onCancel={() => setIsAddingExam(false)}
        onSave={handleAddNewExam}
      />
    );
  }

  return (
    <div className="space-y-6 w-full font-sans text-slate-900">
      {/* Top Metric Cards */}
      <ExamStatsCards
        activeCard={activeCard}
        setActiveCard={setActiveCard}
        totalExamsCount={examsList.length + completedExamsList.length}
        activeExamsCount={examsList.filter((e) => e.status === "Open").length}
        upcomingExamsCount={examsList.filter((e) => e.status === "Upcoming").length}
        completedExamsCount={completedExamsList.length}
      />

      {/* Filter and Search Bar with working Add Exam trigger */}
      <ExamFilterBar
        searchTerm={searchTerm}
        setSearchTerm={setSearchTerm}
        onAddExam={() => setIsAddingExam(true)}
      />

      {/* Data Table */}
      {activeCard === "completed" ? (
        <CompletedExamsTable
          completedExams={filteredCompletedExams}
          currentPage={currentPage}
          setCurrentPage={setCurrentPage}
          itemsPerPage={itemsPerPage}
          setItemsPerPage={setItemsPerPage}
        />
      ) : (
        <ExamTable
          exams={filteredExams}
          currentPage={currentPage}
          setCurrentPage={setCurrentPage}
          totalExamsCount={examsList.length}
        />
      )}
    </div>
  );
}

export function ExamsPanel() {
  return (
    <Suspense fallback={<div className="p-4 text-slate-500 font-semibold">Loading exams...</div>}>
      <ExamsContent />
    </Suspense>
  );
}

export default ExamsPanel;
