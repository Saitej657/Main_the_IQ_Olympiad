"use client";

import { useState, useEffect, ReactNode } from "react";
import { Sidebar } from "./_components/common/Sidebar";
import { DashboardFiltersProvider } from "./_components/common/DashboardFilters";
import { Header } from "./_components/common/Header";
import { mockSchoolProfile } from "./_data/mockData";
import { SchoolProfile } from "./_types/dashboard";
import { getSchoolAdminDashboard } from "@/lib/api/services/school-admin.service";

export default function SchoolAdminLayout({ children }: { children: ReactNode }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [profile, setProfile] = useState<SchoolProfile>(mockSchoolProfile);

  useEffect(() => {
    const controller = new AbortController();
    getSchoolAdminDashboard(controller.signal)
      .then((data) => {
        if (data?.school?.schoolName) {
          setProfile((prev) => ({
            ...prev,
            name: data.school.schoolName,
            adminName: data.school.principalName || prev.adminName,
          }));
        }
      })
      .catch(() => {
        // Keep default header if unauthenticated or request aborted
      });
    return () => controller.abort();
  }, []);

  return (
    <DashboardFiltersProvider>
    <div className="h-screen bg-[#F7F8FC] flex text-slate-900 font-sans overflow-hidden">
      {/* Sidebar Navigation */}
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      {/* Main Right Shell */}
      <div className="flex-1 flex flex-col min-w-0 h-screen overflow-hidden">
        {/* Top Header */}
        <Header
          profile={profile}
          onToggleSidebar={() => setSidebarOpen((prev) => !prev)}
        />

        {/* Dynamic Page Children Container */}
        <main className="flex-1 p-4 md:p-6 lg:p-8 space-y-6 overflow-y-auto w-full">
          {children}
        </main>
      </div>

      {/* Mobile Backdrop */}
      {sidebarOpen && (
        <div
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm z-30 lg:hidden"
          aria-hidden="true"
        />
      )}
    </div>
    </DashboardFiltersProvider>
  );
}
