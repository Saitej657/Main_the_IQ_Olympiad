import { Building2, Users, Ban, Hourglass } from "lucide-react";

export const schoolsStatCardsData = [
  {
    id: "all",
    title: "Total Schools",
    value: "0",
    subtitle: "All registered schools",
    subtitleColor: "text-slate-400 font-semibold",
    icon: Building2,
    bg: "bg-purple-100/70",
    text: "text-purple-600",
    borderColor: "border-2 border-purple-500 shadow-sm",
  },
  {
    id: "Active",
    title: "Active Schools",
    value: "0",
    subtitle: "0% of total",
    subtitleColor: "text-emerald-600 font-bold",
    icon: Users,
    bg: "bg-emerald-100/70",
    text: "text-emerald-600",
    borderColor: "border-2 border-emerald-400 shadow-sm",
  },
  {
    id: "Inactive",
    title: "Inactive Schools",
    value: "0",
    subtitle: "0% of total",
    subtitleColor: "text-red-500 font-bold",
    icon: Ban,
    bg: "bg-red-100/70",
    text: "text-red-500",
    borderColor: "border-2 border-red-400 shadow-sm",
  },
  {
    id: "Pending",
    title: "Pending Schools",
    value: "0",
    subtitle: "0% of total",
    subtitleColor: "text-amber-500 font-bold",
    icon: Hourglass,
    bg: "bg-amber-100/70",
    text: "text-amber-500",
    borderColor: "border-2 border-amber-400 shadow-sm",
  },
];

export interface SchoolRecord {
  id: string;
  num: number;
  name: string;
  code: string;
  admin: string;
  email: string;
  phone: string;
  location: string;
  branch: string;
  students: string;
  exams: string;
  status: "Active" | "Inactive" | "Pending";
  avatarBg: string;
}

export const allSchoolsListData: SchoolRecord[] = [];
