import {
  ReportStatCardData,
  ClassDistributionItem,
  TopSchoolRecord,
  RecentReportItem,
  OlympiadParticipationItem,
  SchoolByStateItem,
  SchoolByTypeItem,
  SchoolTrendItem,
  TotalSchoolDetailedRecord,
} from "./types";

export const reportStatCardsData: ReportStatCardData[] = [
  { id: "schools", title: "Total Schools", value: "0", change: "0% vs last month", isPositive: true, colorTheme: "purple", sparklineData: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0] },
  { id: "students", title: "Total Students", value: "0", change: "0% vs last month", isPositive: true, colorTheme: "green", sparklineData: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0] },
  { id: "tests", title: "Tests Conducted", value: "0", change: "0% vs last month", isPositive: true, colorTheme: "orange", sparklineData: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0] },
  { id: "participation", title: "Participation Rate", value: "0%", change: "0% vs last month", isPositive: true, colorTheme: "blue", sparklineData: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0] },
  { id: "avg_score", title: "Avg. Score", value: "0%", change: "0% vs last month", isPositive: true, colorTheme: "red", sparklineData: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0] },
];

export const schoolsByStateData: SchoolByStateItem[] = [];

export const schoolsByTypeData: SchoolByTypeItem[] = [];

export const schoolsTrendData: SchoolTrendItem[] = [];

export const totalSchoolsDetailedData: TotalSchoolDetailedRecord[] = [];

export const classDistributionData: ClassDistributionItem[] = [];

export const topSchoolsData: TopSchoolRecord[] = [];

export const recentReportsData: RecentReportItem[] = [];

export const olympiadParticipationData: OlympiadParticipationItem[] = [];
