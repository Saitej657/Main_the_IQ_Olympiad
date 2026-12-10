import {
  StatMetric,
  PerformanceTrendPoint,
  DonutCategory,
  ReportItem,
  MeritStudentItem,
} from "./types";

export const STAT_METRICS: StatMetric[] = [
  {
    id: "appeared",
    title: "Appeared Students",
    value: "0",
    subtext: "Across all exams",
    iconType: "appeared",
  },
  {
    id: "qualified",
    title: "Qualified Students",
    value: "0",
    subtext: "0% qualification rate",
    badge: "0%",
    iconType: "qualified",
  },
  {
    id: "avg",
    title: "Avg Students Score",
    value: "0%",
    subtext: "Across all exams",
    iconType: "avg",
  },
  {
    id: "merit",
    title: "Merit Student",
    value: "-",
    subtext: "No data",
    iconType: "merit",
  },
];

export const PERFORMANCE_TRENDS: PerformanceTrendPoint[] = [];

export const DONUT_CATEGORIES: DonutCategory[] = [];

export const RECENT_REPORTS: ReportItem[] = [];

export const MERIT_STUDENTS_LIST: MeritStudentItem[] = [];
