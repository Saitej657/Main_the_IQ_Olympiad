"use client";

import { useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { ArrowLeft, ChevronDown, Menu } from "lucide-react";
import { getAcademicYearOptions, getCurrentAcademicYear } from "@/lib/academicYear";
import { SchoolProfile } from "../../_types/dashboard";

interface HeaderProps {
  profile: SchoolProfile;
  onToggleSidebar?: () => void;
  onBack?: () => void;
}

export function Header({ profile, onToggleSidebar, onBack }: HeaderProps) {
  const pathname = usePathname();
  const router = useRouter();
  const [selectedYear, setSelectedYear] = useState(getCurrentAcademicYear());

  const handleBack = () => {
    if (onBack) {
      onBack();
      return;
    }

    if (typeof window !== "undefined") {
      const event = new CustomEvent("school-admin-back-click", { cancelable: true });
      const wasNotCancelled = window.dispatchEvent(event);

      if (!wasNotCancelled) {
        return;
      }
    }

    if (pathname && pathname !== "/dashboard/school-admin" && pathname.startsWith("/dashboard/school-admin")) {
      if (typeof window !== "undefined" && window.history.length > 2) {
        router.back();
      } else {
        router.push("/dashboard/school-admin");
      }
      return;
    }

    router.push("/dashboard/school-admin");
  };

  const getBreadcrumb = () => {
    if (pathname?.includes("/students")) {
      return (
        <span className="text-secondary text-slate-500 font-normal">
          Dashboard <span className="text-purple-700 font-bold ml-1">Students</span>
        </span>
      );
    }
    if (pathname?.includes("/exam-registration")) {
      return (
        <span className="text-secondary text-slate-500 font-normal">
          Dashboard <span className="text-purple-700 font-bold ml-1">Exam Registration</span>
        </span>
      );
    }
    if (pathname?.includes("/exams")) {
      return (
        <span className="text-secondary text-slate-500 font-normal">
          Dashboard <span className="text-purple-700 font-bold ml-1">Exams</span>
        </span>
      );
    }
    if (pathname?.includes("/results")) {
      return (
        <span className="text-secondary text-slate-500 font-normal">
          Dashboard <span className="text-purple-700 font-bold ml-1">Results</span>
        </span>
      );
    }
    return <span className="text-secondary text-slate-500 font-normal">{profile.welcomeMessage}</span>;
  };

  return (
    <header className="bg-white border-b border-slate-200/80 px-6 py-4 flex flex-col md:flex-row md:items-center justify-between gap-4 sticky top-0 z-20">
      {/* Left Back Button, Sidebar Toggle & Title */}
      <div className="flex items-center space-x-3">
        <button
          onClick={onToggleSidebar}
          className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
          aria-label="Toggle Navigation"
        >
          <Menu className="w-5 h-5" />
        </button>

        <button
          onClick={handleBack}
          className="p-2 text-slate-600 hover:text-purple-700 hover:bg-purple-50 active:scale-95 rounded-full transition-all border border-slate-200 cursor-pointer shadow-xs"
          title="Go Back"
          aria-label="Go Back"
        >
          <ArrowLeft className="w-5 h-5" />
        </button>

        <div>
          <h1 className="text-h1 font-bold text-slate-900 tracking-tight">
            {profile.name}
          </h1>
          <div className="mt-0.5">{getBreadcrumb()}</div>
        </div>
      </div>

      {/* Right Controls */}
      <div className="flex items-center space-x-4 self-end md:self-auto">
        <div className="relative">
          <div className="flex flex-col text-right pr-7">
            <span className="text-[10px] uppercase font-bold text-slate-400">Academic Year</span>
            <select
              value={selectedYear}
              onChange={(e) => setSelectedYear(e.target.value)}
              className="appearance-none bg-transparent text-menu font-bold text-slate-800 cursor-pointer focus:outline-none"
            >
              {getAcademicYearOptions(selectedYear).map((year) => (
                <option key={year} value={year}>
                  {year}
                </option>
              ))}
            </select>
          </div>
          <ChevronDown className="w-4 h-4 text-slate-500 absolute right-1 top-1/2 -translate-y-1/2 pointer-events-none" />
        </div>

        {/* Role Indicator */}
        <div className="px-3 py-1.5 rounded-full bg-purple-50 border border-purple-200/80">
          <span className="text-xs font-extrabold text-purple-700 uppercase tracking-wider">
            School Admin
          </span>
        </div>
      </div>
    </header>
  );
}
