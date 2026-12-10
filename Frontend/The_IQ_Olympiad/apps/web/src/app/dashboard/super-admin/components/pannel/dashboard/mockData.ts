import {
  GraduationCap,
  Users,
  BookOpen,
  Radio,
  Calendar,
  LucideIcon,
} from "lucide-react";

export const statCards = [
  { id: "schools", title: "Total Schools", value: "0", icon: GraduationCap, bg: "bg-purple-100/70", text: "text-purple-600", linkTab: "schools" },
  { id: "students", title: "Total Students", value: "0", icon: Users, bg: "bg-blue-100/70", text: "text-blue-600", linkTab: "students" },
  { id: "practice", title: "Practice Series", value: "0", icon: BookOpen, bg: "bg-purple-100/70", text: "text-purple-600", linkTab: "olympiads" },
  { id: "active-exams", title: "Active Exams (Live Now)", value: "0", icon: Radio, bg: "bg-pink-100/70", text: "text-pink-600", linkTab: "olympiads" },
  { id: "upcoming-exams", title: "Upcoming Exams", value: "0", icon: Calendar, bg: "bg-blue-100/70", text: "text-blue-600", linkTab: "olympiads" },
];

export const upcomingExamsOverviewData: {
  id: number;
  name: string;
  olympiad: string;
  classLevel: string;
  date: string;
  registrations: string;
}[] = [];

export const activeExamsOverviewData: {
  id: number;
  name: string;
  olympiad: string;
  classLevel: string;
  participants: string;
  attempts: string;
  participationRate: string;
  avgScore: string;
}[] = [];

export const practiceSeriesData: {
  id: number;
  name: string;
  olympiad: string;
  classLevel: string;
  participants: string;
  attempts: string;
  participationRate: string;
  avgScore: string;
}[] = [];

export const recentActivities: {
  id: string;
  title: string;
  subtitle: string;
  time: string;
  icon: LucideIcon;
  bg: string;
  text: string;
}[] = [];

export const allRecentActivities: {
  id: string;
  title: string;
  subtitle: string;
  time: string;
  date: string;
  category: string;
  icon: LucideIcon;
  bg: string;
  text: string;
}[] = [];

export const topSchools: {
  rank: number;
  name: string;
  students: string;
  exams: string;
}[] = [];

export const activeExamsList: {
  rank: number;
  name: string;
  olympiad: string;
  students: string;
  time: string;
  status: string;
}[] = [];
