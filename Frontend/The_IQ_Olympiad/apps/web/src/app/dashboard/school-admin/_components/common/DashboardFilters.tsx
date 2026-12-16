"use client";

import { createContext, useContext, useMemo, useState, type ReactNode } from "react";
import { getCurrentAcademicYear, isAcademicYear } from "@/lib/academicYear";

interface DashboardFiltersValue {
  yearChoice: string;
  customYear: string;
  academicYear: string;
  setYearChoice: (value: string) => void;
  setCustomYear: (value: string) => void;
}

const DashboardFiltersContext = createContext<DashboardFiltersValue | null>(null);

export function DashboardFiltersProvider({ children }: { children: ReactNode }) {
  const currentYear = getCurrentAcademicYear();
  const [yearChoice, setYearChoice] = useState(currentYear);
  const [customYear, setCustomYear] = useState("");
  const trimmedCustomYear = customYear.trim();
  const academicYear =
    yearChoice === "custom"
      ? isAcademicYear(trimmedCustomYear)
        ? trimmedCustomYear
        : ""
      : yearChoice;

  const value = useMemo(
    () => ({
      yearChoice,
      customYear,
      academicYear,
      setYearChoice,
      setCustomYear,
    }),
    [yearChoice, customYear, academicYear]
  );

  return (
    <DashboardFiltersContext.Provider value={value}>
      {children}
    </DashboardFiltersContext.Provider>
  );
}

export function useDashboardFilters() {
  const value = useContext(DashboardFiltersContext);
  if (!value) {
    throw new Error("useDashboardFilters must be used inside DashboardFiltersProvider");
  }
  return value;
}
