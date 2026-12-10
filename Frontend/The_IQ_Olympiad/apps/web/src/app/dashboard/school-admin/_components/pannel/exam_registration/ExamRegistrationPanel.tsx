"use client";

import React, { useState, useEffect, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { ActiveCardType, ExamRegistrationRecord, ClosedExamRecord } from "./types";
import { initialExamRegistrations, initialClosedExamsList } from "./mockData";
import { ExamRegistrationStats } from "./ExamRegistrationStats";
import { ExamRegistrationFilters } from "./ExamRegistrationFilters";
import { ExamRegistrationTable } from "./ExamRegistrationTable";
import { ClosedExamsTable } from "./ClosedExamsTable";
import { listSchoolAdminRegistrations } from "@/lib/api/services/school-admin.service";

function ExamRegistrationContent() {
  const searchParams = useSearchParams();
  const statusParam = searchParams.get("status");

  const [activeCard, setActiveCard] = useState<ActiveCardType>(
    statusParam === "pending" ? "pending" : "all"
  );

  useEffect(() => {
    if (statusParam === "pending") {
      setActiveCard("pending");
    }
  }, [statusParam]);

  const [searchTerm, setSearchTerm] = useState("");
  const [selectedExam, setSelectedExam] = useState("All Exams");
  const [selectedClass, setSelectedClass] = useState("All Classes");
  const [selectedStatus, setSelectedStatus] = useState("All Status");
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage, setItemsPerPage] = useState(10);

  const [registrationsList, setRegistrationsList] = useState<ExamRegistrationRecord[]>(
    initialExamRegistrations
  );
  const [closedExamsList, setClosedExamsList] = useState<ClosedExamRecord[]>(
    initialClosedExamsList
  );

  useEffect(() => {
    const controller = new AbortController();
    listSchoolAdminRegistrations(controller.signal)
      .then((data) => {
        setRegistrationsList(
          data.registrations.map((r) => ({
            id: String(r.id ?? ""),
            studentId: String(r.studentId ?? ""),
            studentName: String(r.studentName ?? ""),
            className: String(r.className ?? ""),
            examName: String(r.examName ?? ""),
            schedule: String(r.schedule ?? ""),
            registrationDate: String(r.registrationDate ?? ""),
            status: (r.status as ExamRegistrationRecord["status"]) || "Registered",
            avatarBg: String(r.avatarBg ?? "bg-blue-100 text-blue-700"),
          }))
        );
        setClosedExamsList(
          data.closedExams.map((e) => ({
            id: String(e.id ?? ""),
            badgeText: String(e.badgeText ?? "EX"),
            badgeBg: String(e.badgeBg ?? "bg-[#6B46C1] text-white"),
            examName: String(e.examName ?? ""),
            subtitle: String(e.subtitle ?? ""),
            code: String(e.code ?? ""),
            classes: String(e.classes ?? ""),
            category: String(e.category ?? ""),
            categoryBg: String(e.categoryBg ?? "bg-purple-100/80 text-purple-700"),
            registrationPeriod: String(e.registrationPeriod ?? ""),
            closedOn: String(e.closedOn ?? ""),
            totalRegistrations: Number(e.totalRegistrations ?? 0),
            status: "Closed",
          }))
        );
      })
      .catch(() => {
        // Keep empty state on failure
      });
    return () => controller.abort();
  }, []);

  const filteredRegistrations = registrationsList.filter((item) => {
    const matchesSearch =
      item.studentName.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.studentId.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.examName.toLowerCase().includes(searchTerm.toLowerCase());

    const matchesExam = selectedExam === "All Exams" || item.examName.includes(selectedExam);
    const matchesClass = selectedClass === "All Classes" || item.className === selectedClass;

    let matchesStatus = selectedStatus === "All Status" || item.status === selectedStatus;

    if (activeCard === "pending") {
      matchesStatus = item.status === "Pending";
    }

    return matchesSearch && matchesExam && matchesClass && matchesStatus;
  });

  const filteredClosedExams = closedExamsList.filter((item) => {
    const matchesSearch =
      item.examName.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.code.toLowerCase().includes(searchTerm.toLowerCase());

    const matchesExam = selectedExam === "All Exams" || item.examName.includes(selectedExam);
    const matchesClass = selectedClass === "All Classes" || item.classes.includes(selectedClass);

    return matchesSearch && matchesExam && matchesClass;
  });

  // Real CSV File Downloader
  const handleExportCSV = () => {
    const dataToExport = filteredRegistrations.map((item) => ({
      "Student Name": item.studentName,
      "Student ID": item.studentId,
      "Class": item.className,
      "Exam Name": item.examName,
      "Schedule": item.schedule,
      "Registration Date": item.registrationDate,
      "Status": item.status,
    }));

    if (!dataToExport.length) return;
    const headers = Object.keys(dataToExport[0]);
    const csvLines = [
      headers.join(","),
      ...dataToExport.map((row) =>
        headers.map((h) => `"${String(row[h as keyof typeof row]).replace(/"/g, '""')}"`).join(",")
      ),
    ];

    const blob = new Blob([csvLines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.setAttribute("href", url);
    link.setAttribute("download", `exam_registrations_report_${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6 w-full font-sans text-slate-900">
      {/* Top Metric Cards */}
      <ExamRegistrationStats
        activeCard={activeCard}
        setActiveCard={setActiveCard}
        totalRegistrationsCount={registrationsList.length}
        pendingCount={registrationsList.filter((r) => r.status === "Pending").length}
        closedCount={closedExamsList.length}
      />

      {/* Filter and Search Bar with Working Export */}
      <ExamRegistrationFilters
        searchTerm={searchTerm}
        setSearchTerm={setSearchTerm}
        selectedExam={selectedExam}
        setSelectedExam={setSelectedExam}
        selectedClass={selectedClass}
        setSelectedClass={setSelectedClass}
        selectedStatus={selectedStatus}
        setSelectedStatus={setSelectedStatus}
        onExport={handleExportCSV}
      />

      {/* Data Table View */}
      {activeCard === "closed" ? (
        <ClosedExamsTable
          closedExams={filteredClosedExams}
          currentPage={currentPage}
          setCurrentPage={setCurrentPage}
          itemsPerPage={itemsPerPage}
          setItemsPerPage={setItemsPerPage}
        />
      ) : (
        <ExamRegistrationTable
          registrations={filteredRegistrations}
          currentPage={currentPage}
          setCurrentPage={setCurrentPage}
          totalRecordsCount={filteredRegistrations.length}
          activeCard={activeCard}
        />
      )}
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
