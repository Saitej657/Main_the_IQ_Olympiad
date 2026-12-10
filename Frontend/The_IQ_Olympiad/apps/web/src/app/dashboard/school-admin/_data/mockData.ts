import {
  SchoolProfile,
  StatMetric,
  SubjectMetric,
  RegistrationStatus,
  ActivityItem,
  UpcomingExam,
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
    id: "pending-registrations",
    label: "Pending Registrations",
    value: "0",
    subtitle: "Need attention",
    subtitleColor: "text-amber-600 font-medium",
    iconName: "clock",
    iconBgColor: "bg-amber-100/70",
    iconColor: "text-amber-600",
  },
  {
    id: "upcoming-exams",
    label: "Upcoming Exams",
    value: "0",
    subtitle: "In next 30 days",
    subtitleColor: "text-purple-600 font-medium",
    iconName: "calendar",
    iconBgColor: "bg-purple-100/70",
    iconColor: "text-purple-600",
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
    id: "english",
    name: "English",
    iconName: "book",
    iconBgColor: "bg-purple-100/80",
    iconColor: "text-purple-600",
    borderColor: "border-purple-200/80",
    avgScore: "0%",
    passRate: "0%",
    studentCount: 0,
  },
];

export const mockRegistrationStatus: RegistrationStatus = {
  registeredCount: 0,
  registeredPercentage: 0,
  pendingCount: 0,
  pendingPercentage: 0,
  rejectedCount: 0,
  rejectedPercentage: 0,
  totalStudents: 0,
};

export const mockActivityLogs: ActivityItem[] = [];

export const mockUpcomingExams: UpcomingExam[] = [];
