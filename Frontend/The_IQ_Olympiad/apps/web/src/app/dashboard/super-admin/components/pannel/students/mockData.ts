import { Users, UserCheck, UserX } from "lucide-react";

export const studentStatCardsData = [
  {
    id: "total",
    title: "Total Registered Students",
    value: "0",
    subtitle: "All time",
    icon: Users,
    iconBg: "bg-purple-100/70 text-purple-600",
    strokeColor: "#9333EA",
    percentage: null,
    activeBorder: "border-2 border-purple-600 shadow-sm",
  },
  {
    id: "active",
    title: "Active Students",
    value: "0",
    subtitle: "Active now",
    icon: UserCheck,
    iconBg: "bg-emerald-100/70 text-emerald-600",
    strokeColor: "#10B981",
    percentage: "0%",
    percentageColor: "bg-emerald-100 text-emerald-700 font-extrabold",
    activeBorder: "border-2 border-emerald-400 shadow-sm",
  },
  {
    id: "inactive",
    title: "Inactive Students",
    value: "0",
    subtitle: "Inactive",
    icon: UserX,
    iconBg: "bg-pink-100/70 text-pink-600",
    strokeColor: "#EF4444",
    percentage: "0%",
    percentageColor: "bg-red-100 text-red-600 font-extrabold",
    activeBorder: "border-2 border-red-500 shadow-sm",
  },
];

export interface StudentSchoolRecord {
  id: string;
  sNo: number;
  name: string;
  code: string;
  branch: string;
  location: string;
  avatarBg: string;
}

export const studentSchoolsListData: StudentSchoolRecord[] = [];

export interface RegisteredStudentDetail {
  id: string;
  sNo: number;
  initials: string;
  name: string;
  regId: string;
  rollNo: string;
  className: string;
  schoolName: string;
  olympiad: string;
  registeredOn: string;
  avatarBg: string;
}

export const activeStudentsListData: RegisteredStudentDetail[] = [];

export const inactiveStudentsListData: RegisteredStudentDetail[] = [];
