"use client";

import React, { useState, useMemo, useEffect } from "react";
import { ApiError, getMyDemoExamResults } from "@/lib/api";
import { getAccessToken } from "@/lib/auth/token-storage";
import { StudentPanelChrome } from "../Common/StudentPanelChrome";
import { Sidebar } from "../Common/Sidebar";
import { HeaderBar } from "../Common/HeaderBar";
import { PerformanceModal } from "../Common/PerformanceModal";
import {
  ResultsTopStats,
  OlympiadsResultsTable,
  PracticeResultsTable,
  StudentAnalyticsCard,
  ResultsBottomBanner,
  OlympiadScorecardModal,
  PracticeResultsModal,
  PRACTICE_RESULTS_DATA,
  type OlympiadResultRecord,
  type PracticeResultRecord,
} from "./Results/index";
import {
  getCompletedExamResults,
  mapDemoExamResultToStored,
  mapStoredResultToOlympiadResultRecord,
  saveCompletedExamResult,
  type StoredExamResult,
} from "../../lib/examResultsStorage";

interface ResultsPanelProps {
  activeTab?: string;
  onSelectTab?: (tabId: string) => void;
}

export default function ResultsPanel({
  activeTab = "results",
  onSelectTab,
}: ResultsPanelProps) {
  const [isOverallPerformanceModalOpen, setIsOverallPerformanceModalOpen] = useState(false);
  const [selectedOlympiadResult, setSelectedOlympiadResult] = useState<OlympiadResultRecord | null>(null);
  const [selectedPracticeResult, setSelectedPracticeResult] = useState<PracticeResultRecord | null>(null);
  const [isPracticeModalOpen, setIsPracticeModalOpen] = useState(false);
  const [selectedSubject, setSelectedSubject] = useState("All Subjects");
  const [completedResults, setCompletedResults] = useState<StoredExamResult[]>([]);

  useEffect(() => {
    let cancelled = false;

    async function loadResults() {
      const local = getCompletedExamResults();
      if (!cancelled) {
        setCompletedResults(local);
      }

      const token = getAccessToken();
      if (!token) {
        return;
      }

      try {
        const remote = await getMyDemoExamResults(token);
        if (cancelled) {
          return;
        }
        const mapped = remote.map((row) =>
          mapDemoExamResultToStored({
            ...row,
            resultId: row.id,
          })
        );
        mapped.forEach((row) => saveCompletedExamResult(row));
        setCompletedResults(mapped.length > 0 ? mapped : getCompletedExamResults());
      } catch (error) {
        // Super-admin token leftovers used to 403 here; keep local results instead.
        if (!(error instanceof ApiError && error.statusCode === 403)) {
          console.error("Failed to load stored exam results", error);
        }
      }
    }

    void loadResults();
    return () => {
      cancelled = true;
    };
  }, []);

  const allOlympiadResults = useMemo(() => {
    return completedResults.map(mapStoredResultToOlympiadResultRecord);
  }, [completedResults]);

  // Filtered Olympiad Results based on selected subject
  const filteredOlympiadResults = useMemo(() => {
    if (selectedSubject === "All Subjects") {
      return allOlympiadResults;
    }
    return allOlympiadResults.filter((item) => {
      if (selectedSubject === "Science") return item.iconType === "science" || item.subjectSlug === "science";
      if (selectedSubject === "Mathematics") return item.iconType === "math" || item.subjectSlug === "math" || item.subjectSlug === "mathematics";
      if (selectedSubject === "English") return item.iconType === "english" || item.subjectSlug === "english";
      if (selectedSubject === "Cyber") return item.iconType === "cyber" || item.subjectSlug === "cyber";
      if (selectedSubject === "IQ") return item.iconType === "iq" || item.subjectSlug === "iq" || item.name.toLowerCase().includes("iq");
      if (selectedSubject === "Logical Reasoning") return item.iconType === "reasoning" || item.subjectSlug.includes("reasoning") || item.name.toLowerCase().includes("reasoning");
      return true;
    });
  }, [selectedSubject, allOlympiadResults]);

  const handleSelectOlympiadResult = (result: OlympiadResultRecord) => {
    setSelectedOlympiadResult(result);
  };

  const handleViewAllOlympiadResults = () => {
    if (filteredOlympiadResults.length === 1) {
      setSelectedOlympiadResult(filteredOlympiadResults[0]);
    } else {
      setIsOverallPerformanceModalOpen(true);
    }
  };

  const handleViewAllPractice = () => {
    setSelectedPracticeResult(null);
    setIsPracticeModalOpen(true);
  };

  const handleSelectPracticeRow = (practice: PracticeResultRecord) => {
    setSelectedPracticeResult(practice);
    setIsPracticeModalOpen(true);
  };

  return (
    <StudentPanelChrome activeTab={activeTab} onSelectTab={onSelectTab}>
      {({ student, activeTab, onSelectTab }) => (
        <div className="flex h-screen overflow-hidden bg-[#F8FAFC] font-sans antialiased text-slate-900">
          {/* Sidebar Navigation */}
          <Sidebar
            student={student}
            activeTab={activeTab}
            onSelectTab={onSelectTab}
          />

          {/* Main Content Area */}
          <div className="flex-1 flex flex-col h-screen overflow-y-auto min-w-0">
            <HeaderBar student={student} onSelectTab={onSelectTab} />

            <main className="flex-1 p-4 md:p-6 space-y-4 sm:space-y-5">
              {/* Top 3 Metric Cards */}
              <ResultsTopStats />

              {/* Middle 2-Column Grid: Olympiads Results & Practice Results */}
              <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 sm:gap-5 items-stretch">
                <OlympiadsResultsTable
                  results={filteredOlympiadResults}
                  selectedSubject={selectedSubject}
                  onSelectSubject={setSelectedSubject}
                  onViewAll={handleViewAllOlympiadResults}
                  onSelectResult={handleSelectOlympiadResult}
                />

                <PracticeResultsTable
                  results={PRACTICE_RESULTS_DATA}
                  onViewAll={handleViewAllPractice}
                  onSelectPractice={handleSelectPracticeRow}
                />
              </div>

              {/* Full-width Student Analytics */}
              <StudentAnalyticsCard />

              {/* Bottom Banner Strip */}
              <ResultsBottomBanner />
            </main>
          </div>

          {/* Specific Subject Olympiad Scorecard Modal Popup */}
          <OlympiadScorecardModal
            isOpen={selectedOlympiadResult !== null}
            onClose={() => setSelectedOlympiadResult(null)}
            result={selectedOlympiadResult}
            initialTab="review"
          />

          {/* Practice Results Modal Popup */}
          <PracticeResultsModal
            isOpen={isPracticeModalOpen}
            onClose={() => setIsPracticeModalOpen(false)}
            results={PRACTICE_RESULTS_DATA}
            selectedPractice={selectedPracticeResult}
          />

          {/* Overall Performance Modal Popup */}
          <PerformanceModal
            isOpen={isOverallPerformanceModalOpen}
            onClose={() => setIsOverallPerformanceModalOpen(false)}
          />
        </div>
      )}
    </StudentPanelChrome>
  );
}
