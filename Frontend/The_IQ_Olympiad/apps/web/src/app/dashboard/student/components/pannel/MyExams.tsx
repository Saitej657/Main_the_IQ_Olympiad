"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError, recordLiveExamAcknowledgement } from "@/lib/api";
import { getAccessToken } from "@/lib/auth/token-storage";
import { StudentPanelChrome } from "../Common/StudentPanelChrome";
import { Sidebar } from "../Common/Sidebar";
import { HeaderBar } from "../Common/HeaderBar";
import { ExamInstructionsStep } from "../Common/ExamInstructionsStep";
import { ExamAcknowledgementStep } from "../Common/ExamAcknowledgementStep";

interface MyExamsPanelProps {
  activeTab?: string;
  initialSubtab?: "upcoming" | "completed";
  onSelectTab?: (tabId: string, subtabId?: string) => void;
  examId?: string;
}

export default function MyExamsPanel({ activeTab = "exams", onSelectTab, examId = "68d123abc" }: MyExamsPanelProps) {
  const router = useRouter();
  const [step, setStep] = useState<"instructions" | "acknowledgement">("instructions");
  const [isStarting, setIsStarting] = useState(false);
  const [startError, setStartError] = useState<string | null>(null);

  const handleStartExam = async () => {
    if (isStarting) return;
    setIsStarting(true);
    setStartError(null);

    try {
      const token = getAccessToken("student");
      if (!token) {
        throw new Error("Please log in as a student before starting the exam.");
      }

      await recordLiveExamAcknowledgement(examId, token);

      const examUrl = `/exam/${examId}`;
      if (typeof window !== "undefined") {
        window.open(examUrl, "_blank");
      } else {
        router.push(examUrl);
      }
    } catch (error) {
      if (error instanceof ApiError) {
        setStartError(error.message);
      } else if (error instanceof Error) {
        setStartError(error.message);
      } else {
        setStartError("Could not record your acknowledgement. Please try again.");
      }
    } finally {
      setIsStarting(false);
    }
  };

  return (
    <StudentPanelChrome activeTab={activeTab} onSelectTab={onSelectTab}>
      {({ student, activeTab, onSelectTab }) => (
        <div className="flex h-dvh w-full max-w-[100dvw] overflow-x-hidden overflow-y-hidden bg-[#F8FAFC] font-sans antialiased text-slate-900 box-border">
          <Sidebar student={student} activeTab={activeTab} onSelectTab={onSelectTab} />

          <div className="flex-1 flex flex-col h-dvh min-w-0 max-w-full overflow-x-hidden overflow-y-auto box-border">
            <HeaderBar student={student} onSelectTab={onSelectTab} />

            <main className="flex-1 p-2.5 sm:p-3 md:p-4 flex flex-col min-w-0 max-w-full overflow-x-hidden box-border">
              {step === "instructions" ? (
                <ExamInstructionsStep onContinue={() => setStep("acknowledgement")} />
              ) : (
                <ExamAcknowledgementStep
                  onBack={() => {
                    setStartError(null);
                    setStep("instructions");
                  }}
                  onStartExam={() => {
                    void handleStartExam();
                  }}
                  isStarting={isStarting}
                  startError={startError}
                />
              )}
            </main>
          </div>
        </div>
      )}
    </StudentPanelChrome>
  );
}
