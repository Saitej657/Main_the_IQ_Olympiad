import { apiRequest } from "../client";
import { getAccessToken } from "@/lib/auth/token-storage";

function getSchoolAdminToken(): string | null {
  return getAccessToken("school-admin");
}

export interface SchoolAdminDashboardResponse {
  school: {
    id: string;
    schoolName: string;
    schoolCode: string;
    email: string;
    phone: string;
    principalName: string;
    website: string;
    address: string;
    branch: string;
  };
  stats: {
    totalStudents: number;
    registeredStudents: number;
    registeredPercentage: number;
    pendingRegistrations: number;
    upcomingExamsCount: number;
    completedExamsCount: number;
  };
  registeredByClass: Array<{
    classNumber: number;
    label: string;
    registeredStudents: number;
  }>;
  resultsByClass: Array<{
    classNumber: number;
    label: string;
    appeared: number;
    qualified: number;
    averageScore: number;
    passRate: number;
  }>;
  resultsSummary: {
    appeared: number;
    qualified: number;
    passRate: number;
    averageScore: number;
  };
  subjectPerformanceByClass: Array<{
    classNumber: number;
    label: string;
    subjects: Record<
      "math" | "science" | "cognitive",
      { averageScore: number; passRate: number; studentCount: number }
    >;
  }>;
  registrationStatus: {
    totalStudents: number;
    registeredCount: number;
    registeredPercentage: number;
    pendingCount: number;
    pendingPercentage: number;
    rejectedCount: number;
    rejectedPercentage: number;
  };
  upcomingExams: Array<{
    id: string;
    name: string;
    code: string;
    examDate: string;
    duration: string;
    registeredCount: number;
    capacityCount: number;
    status: "Open" | "Upcoming" | "Closed";
    registrationEndsDate: string;
  }>;
  activities: Array<{
    id: string;
    title: string;
    description: string;
    type: "student" | "approval" | "creation" | "results" | "update";
    iconType: "check" | "bell" | "lock" | "login";
    createdAt?: string;
  }>;
}

export interface SchoolAdminStudentPayload {
  studentName: string;
  gender?: string;
  dob?: string;
  admissionNo?: string;
  rollNumber?: string;
  bloodGroup?: string;
  aadharNumber?: string;
  phone?: string;
  email?: string;
  className?: string;
  section?: string;
  academicYear?: string;
  guardianName?: string;
  relationship?: string;
  guardianPhone?: string;
  guardianEmail?: string;
  address?: string;
  previousSchool?: string;
  transportRequired?: string;
  medicalCondition?: string;
  hasDevice?: string;
  deviceTypes?: string[];
  status?: string;
  isRegistered?: boolean;
}

export interface SchoolAdminExamPayload {
  examName: string;
  examCode: string;
  subject?: string;
  classes?: string;
  classSelectionType?: string;
  selectedClasses?: string[];
  examDate?: string;
  duration?: string;
  startTime?: string;
  endTime?: string;
  schedule?: string;
  regStartDate?: string;
  regEndDate?: string;
  registrationEnds?: string;
  maxParticipants?: string;
  examFee?: string;
  lateFee?: string;
  instructions?: string;
  examPattern?: string;
  status?: string;
}

export interface SchoolAdminSettingsResponse {
  profile: {
    schoolName: string;
    schoolCode: string;
    principalName: string;
    address: string;
    email: string;
    phone: string;
    website: string;
  };
  notifications: Array<{
    id: string;
    category: "examination" | "general";
    title: string;
    description: string;
    enabled: boolean;
    iconType: "bell" | "users" | "file-check" | "megaphone" | "inbox";
  }>;
  twoFactorEnabled: boolean;
  activities: Array<{
    id: string;
    title: string;
    description: string;
    iconType: "check" | "bell" | "lock" | "login";
    createdAt?: string;
  }>;
}

export async function getSchoolAdminDashboard(signal?: AbortSignal, academicYear?: string) {
  const query = academicYear
    ? `?academicYear=${encodeURIComponent(academicYear)}`
    : "";
  return apiRequest<SchoolAdminDashboardResponse>(`/api/school-admin/dashboard${query}`, {
    method: "GET",
    token: getSchoolAdminToken(),
    signal,
  });
}

export async function listSchoolAdminStudents(signal?: AbortSignal) {
  return apiRequest<Array<Record<string, unknown>>>("/api/school-admin/students", {
    method: "GET",
    token: getSchoolAdminToken(),
    signal,
  });
}

export async function createSchoolAdminStudent(payload: SchoolAdminStudentPayload) {
  return apiRequest<Record<string, unknown>>("/api/school-admin/students", {
    method: "POST",
    body: payload,
    token: getSchoolAdminToken(),
  });
}

export interface BulkCreateSchoolStudentsResponse {
  insertedCount: number;
  skippedCount: number;
  students: Array<Record<string, unknown>>;
  errors: Array<{ row: number; studentName: string; reason: string }>;
}

export async function bulkCreateSchoolAdminStudents(
  students: SchoolAdminStudentPayload[]
) {
  return apiRequest<BulkCreateSchoolStudentsResponse>("/api/school-admin/students/bulk", {
    method: "POST",
    body: { students },
    token: getSchoolAdminToken(),
  });
}

export async function updateSchoolAdminStudent(
  id: string,
  payload: Partial<SchoolAdminStudentPayload>
) {
  return apiRequest<Record<string, unknown>>(
    `/api/school-admin/students/${encodeURIComponent(id)}`,
    {
      method: "PATCH",
      body: payload,
      token: getSchoolAdminToken(),
    }
  );
}

export async function deleteSchoolAdminStudent(id: string) {
  return apiRequest<{ id: string; deleted: boolean }>(
    `/api/school-admin/students/${encodeURIComponent(id)}`,
    {
      method: "DELETE",
      token: getSchoolAdminToken(),
    }
  );
}

export async function listSchoolAdminExams(signal?: AbortSignal) {
  return apiRequest<Array<Record<string, unknown>>>("/api/school-admin/exams", {
    method: "GET",
    token: getSchoolAdminToken(),
    signal,
  });
}

export async function createSchoolAdminExam(payload: SchoolAdminExamPayload) {
  return apiRequest<Record<string, unknown>>("/api/school-admin/exams", {
    method: "POST",
    body: payload,
    token: getSchoolAdminToken(),
  });
}

export async function listSchoolAdminRegistrations(signal?: AbortSignal) {
  return apiRequest<{
    registrations: Array<Record<string, unknown>>;
    closedExams: Array<Record<string, unknown>>;
  }>("/api/school-admin/registrations", {
    method: "GET",
    token: getSchoolAdminToken(),
    signal,
  });
}

export async function getSchoolAdminSettings(signal?: AbortSignal) {
  return apiRequest<SchoolAdminSettingsResponse>("/api/school-admin/settings", {
    method: "GET",
    token: getSchoolAdminToken(),
    signal,
  });
}

export async function updateSchoolAdminProfile(payload: {
  schoolName?: string;
  schoolCode?: string;
  principalName?: string;
  address?: string;
  email?: string;
  phone?: string;
  website?: string;
}) {
  return apiRequest<SchoolAdminSettingsResponse["profile"]>(
    "/api/school-admin/settings/profile",
    {
      method: "PATCH",
      body: payload,
      token: getSchoolAdminToken(),
    }
  );
}

export async function updateSchoolAdminPreferences(payload: {
  notifications?: SchoolAdminSettingsResponse["notifications"];
  twoFactorEnabled?: boolean;
}) {
  return apiRequest<{
    notifications: SchoolAdminSettingsResponse["notifications"];
    twoFactorEnabled: boolean;
  }>("/api/school-admin/settings/preferences", {
    method: "PATCH",
    body: payload,
    token: getSchoolAdminToken(),
  });
}

export interface SchoolAdminResultsResponse {
  results: Array<{
    id: string;
    studentName: string;
    className: string;
    examName: string;
    marksObtained: number;
    totalMarks: number;
    percentage: number;
    avgScorePercentage?: number;
    grade: string;
    gradeBg: string;
    resultStatus: "Pass" | "Fail";
    publishedOn: string;
    avatarBg: string;
    avatarUrl?: string;
  }>;
  appearedStudents: Array<{
    id: string;
    studentName: string;
    className: string;
    examName: string;
    registrationNo: string;
    examDate: string;
    attendanceStatus: "Present" | "Absent";
    status: "Appeared" | "Absent";
    avatarInitial: string;
    avatarColor: string;
    avatarUrl?: string;
  }>;
  summary: {
    appearedCount: number;
    qualifiedCount: number;
    qualifiedPercentage: string;
    avgScore: string;
    meritStudentName: string;
    meritStudentScore: string;
  };
}

export async function getSchoolAdminResults(signal?: AbortSignal) {
  return apiRequest<SchoolAdminResultsResponse>("/api/school-admin/results", {
    method: "GET",
    token: getSchoolAdminToken(),
    signal,
  });
}
