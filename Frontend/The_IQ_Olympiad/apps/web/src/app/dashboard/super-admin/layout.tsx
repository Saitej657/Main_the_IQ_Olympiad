"use client";

import React, { useState } from "react";
import { Sidebar } from "./components/common/Sidebar";
import { Header } from "./components/common/Header";
import SuperAdminAuthGuard from "./SuperAdminAuthGuard";
import SuperAdminDashboard from "./components/pannel/dashboard";
import SchoolsPanel from "./components/pannel/schools";
import StudentsPanel from "./components/pannel/students";
import OlympiadsPanel from "./components/pannel/olympiads";
import AiEnginePanel from "./components/pannel/ai-engine";
import ResultsPanel from "./components/pannel/results";
import CertificatesPanel from "./components/pannel/certificates";
import ReportsPanel from "./components/pannel/reports";
import SettingsPanel from "./components/pannel/settings";

export default function SuperAdminDashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const [activeTab, setActiveTab] = useState("dashboard");
  const [olympiadInitialFilter, setOlympiadInitialFilter] = useState<string>("all");
  const [studentInitialCard, setStudentInitialCard] = useState<string | null>("total");

  const handleSelectTab = (tabId: string, filter?: string) => {
    setActiveTab(tabId);
    if (tabId === "students") {
      setStudentInitialCard(filter || "total");
    }
    if (tabId === "olympiads") {
      setOlympiadInitialFilter(filter || "all");
    }
  };

  const renderActiveTab = () => {
    switch (activeTab) {
      case "dashboard":
        return typeof SuperAdminDashboard === "function" ? <SuperAdminDashboard onSelectTab={handleSelectTab} /> : null;
      case "schools":
        return typeof SchoolsPanel === "function" ? <SchoolsPanel /> : null;
      case "students":
        return typeof StudentsPanel === "function" ? <StudentsPanel initialCard={studentInitialCard} /> : null;
      case "olympiads":
        return typeof OlympiadsPanel === "function" ? <OlympiadsPanel initialFilter={olympiadInitialFilter} /> : null;
      case "ai-engine":
        return typeof AiEnginePanel === "function" ? <AiEnginePanel /> : null;
      case "results":
        return typeof ResultsPanel === "function" ? <ResultsPanel /> : null;
      case "certificates":
        return typeof CertificatesPanel === "function" ? <CertificatesPanel /> : null;
      case "reports":
        return typeof ReportsPanel === "function" ? <ReportsPanel /> : null;
      case "settings":
        return typeof SettingsPanel === "function" ? <SettingsPanel /> : null;
      default:
        return typeof SuperAdminDashboard === "function" ? <SuperAdminDashboard onSelectTab={handleSelectTab} /> : null;
    }
  };

  return (
    <SuperAdminAuthGuard>
      <div className="h-screen bg-[#F8FAFC] flex text-slate-900 font-sans overflow-hidden">
        <Sidebar activeTab={activeTab} onSelectTab={setActiveTab} />

        <div className="flex-1 flex flex-col min-w-0 h-screen overflow-hidden">
          <Header activeTab={activeTab} onSelectTab={setActiveTab} />

          <main className="flex-1 p-6 md:p-8 space-y-6 overflow-y-auto w-full">
            {renderActiveTab()}
            {children}
          </main>
        </div>
      </div>
    </SuperAdminAuthGuard>
  );
}
