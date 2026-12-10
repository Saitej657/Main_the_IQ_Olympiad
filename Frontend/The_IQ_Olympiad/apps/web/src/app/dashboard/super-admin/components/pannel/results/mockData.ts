import {
  RankSheetRecord,
  StudentTotalRecord,
  RegisteredStudentRecord,
  MeritListRecord,
  PublishedResultRecord,
  ResultsStatCardData,
} from "./types";

export const initialRankSheetData: RankSheetRecord[] = [];

export const allStudentsData: StudentTotalRecord[] = [];

export const registeredStudentsData: RegisteredStudentRecord[] = [];

export const meritListData: MeritListRecord[] = [];

export const publishedResultsData: PublishedResultRecord[] = [];

export const resultsStatCardsData: ResultsStatCardData[] = [
  {
    id: "total",
    title: "Total Students",
    value: "0",
    subtitle: "Across all schools",
    iconBg: "bg-purple-100/80",
    iconColor: "text-purple-600",
    activeBorder: "border-2 border-purple-600 shadow-md ring-2 ring-purple-600/10",
    pointerColor: "border-t-purple-600",
  },
  {
    id: "registered",
    title: "Total Registered Students",
    value: "0",
    subtitle: "0% of total students",
    iconBg: "bg-emerald-100/80",
    iconColor: "text-emerald-600",
    activeBorder: "border-2 border-emerald-500 shadow-md ring-2 ring-emerald-500/10",
    pointerColor: "border-t-emerald-500",
  },
  {
    id: "merit",
    title: "Total Merit List",
    value: "0",
    subtitle: "Top performers",
    iconBg: "bg-amber-100/80",
    iconColor: "text-amber-600",
    activeBorder: "border-2 border-purple-600 shadow-md ring-2 ring-purple-600/10",
    pointerColor: "border-t-purple-600",
  },
  {
    id: "published",
    title: "Results Published",
    value: "0",
    subtitle: "Olympiads",
    iconBg: "bg-blue-100/80",
    iconColor: "text-blue-600",
    activeBorder: "border-2 border-purple-600 shadow-md ring-2 ring-purple-600/10",
    pointerColor: "border-t-purple-600",
  },
];
