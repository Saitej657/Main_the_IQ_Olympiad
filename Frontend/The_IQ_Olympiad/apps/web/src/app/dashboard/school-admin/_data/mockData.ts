import {
  SchoolProfile,
  StatMetric,
  SubjectMetric,
  ActivityItem,
} from "../_types/dashboard";

export const mockSchoolProfile: SchoolProfile = {
  name: "School Portal",
  welcomeMessage: "Welcome back, School Administrator!",
  adminName: "Admin",
  academicYears: ["2026-27", "2025-26", "2024-25"],
  currentAcademicYear: "2026-27",
  unreadNotifications: 0,
};

export const mockStatMetrics: StatMetric[] = [
  {
    id: "total-students",
    label: "Total Students",
    value: "0",
    subtitle: "Active students",
    subtitleColor: "text-emerald-600 font-medium",
    iconName: "users",
    iconBgColor: "bg-purple-100/70",
    iconColor: "text-purple-600",
  },
  {
    id: "registered-students",
    label: "Registered Students",
    value: "0",
    subtitle: "0% registered",
    subtitleColor: "text-emerald-600 font-medium",
    iconName: "check-square",
    iconBgColor: "bg-emerald-100/70",
    iconColor: "text-emerald-600",
  },
  {
    id: "exams-completed",
    label: "Exams Completed",
    value: "0",
    subtitle: "Results published",
    subtitleColor: "text-emerald-600 font-medium",
    iconName: "check-circle",
    iconBgColor: "bg-emerald-100/70",
    iconColor: "text-emerald-600",
  },
];

export const mockSubjectMetrics: SubjectMetric[] = [
  {
    id: "math",
    name: "Mathematics",
    iconName: "sigma",
    iconBgColor: "bg-purple-100/80",
    iconColor: "text-purple-600",
    borderColor: "border-purple-200/80",
    avgScore: "0%",
    passRate: "0%",
    studentCount: 0,
  },
  {
    id: "science",
    name: "Science",
    iconName: "flask",
    iconBgColor: "bg-emerald-100/80",
    iconColor: "text-emerald-600",
    borderColor: "border-emerald-200/80",
    avgScore: "0%",
    passRate: "0%",
    studentCount: 0,
  },
  {
    id: "cognitive",
    name: "Cognitive abilities",
    iconName: "brain",
    iconBgColor: "bg-indigo-100/80",
    iconColor: "text-indigo-600",
    borderColor: "border-indigo-200/80",
    avgScore: "0%",
    passRate: "0%",
    studentCount: 0,
  },
];

export const mockActivityLogs: ActivityItem[] = [];
