import { apiRequest } from "../client";
import { getAccessToken } from "@/lib/auth/token-storage";

const SUPER_ADMIN_SCOPE = "super-admin" as const;

function requireToken(): string {
  const token = getAccessToken(SUPER_ADMIN_SCOPE);
  if (!token) {
    throw new Error("Super Admin authentication token is missing.");
  }
  return token;
}

export interface SuperAdminDashboardStats {
  totalSchools: number;
  totalStudents: number;
  practiceSeries: number;
  activeExams: number;
  upcomingExams: number;
}

export interface SuperAdminSchool {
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

export interface SuperAdminStudentRecord {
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

export interface SuperAdminStudentsResponse {
  total: number;
  active: SuperAdminStudentRecord[];
  inactive: SuperAdminStudentRecord[];
}

export interface SuperAdminOlympiadRecord {
  id: string;
  name: string;
  subtitle: string;
  code: string;
  classes: string;
  category: string;
  categoryColor: string;
  status: "Active" | "Upcoming" | "Completed";
  registrations: number | null;
  avatarCode: string;
  avatarBg: string;
  startDate?: string;
  startTime?: string;
  regEndDate?: string;
  regEndTime?: string;
  completedDate?: string;
  completedTime?: string;
}

export interface SuperAdminSettingsResponse {
  profile: {
    name: string;
    email: string;
  };
  platform: {
    platformName: string;
    supportEmail: string;
    supportPhone: string;
    logoIcon: string;
    logoBgColor: string;
  };
}

export async function getSuperAdminDashboard(): Promise<SuperAdminDashboardStats> {
  return apiRequest<SuperAdminDashboardStats>("/api/super-admin/dashboard", {
    method: "GET",
    token: requireToken(),
  });
}

export async function listSuperAdminSchools(): Promise<SuperAdminSchool[]> {
  return apiRequest<SuperAdminSchool[]>("/api/super-admin/schools", {
    method: "GET",
    token: requireToken(),
  });
}

export async function createSuperAdminSchool(
  payload: Record<string, unknown>
): Promise<SuperAdminSchool> {
  return apiRequest<SuperAdminSchool>("/api/super-admin/schools", {
    method: "POST",
    token: requireToken(),
    body: payload,
  });
}

export async function updateSuperAdminSchoolStatus(
  id: string,
  status: "Active" | "Inactive" | "Pending"
): Promise<{ id: string; status: "Active" | "Inactive" | "Pending" }> {
  return apiRequest<{ id: string; status: "Active" | "Inactive" | "Pending" }>(
    `/api/super-admin/schools/${encodeURIComponent(id)}/status`,
    {
      method: "PATCH",
      token: requireToken(),
      body: { status },
    }
  );
}

export async function listSuperAdminStudents(): Promise<SuperAdminStudentsResponse> {
  return apiRequest<SuperAdminStudentsResponse>("/api/super-admin/students", {
    method: "GET",
    token: requireToken(),
  });
}

export async function createSuperAdminStudent(
  payload: Record<string, unknown>
): Promise<SuperAdminStudentRecord> {
  return apiRequest<SuperAdminStudentRecord>("/api/super-admin/students", {
    method: "POST",
    token: requireToken(),
    body: payload,
  });
}

export async function listSuperAdminOlympiads(): Promise<SuperAdminOlympiadRecord[]> {
  return apiRequest<SuperAdminOlympiadRecord[]>("/api/super-admin/olympiads", {
    method: "GET",
    token: requireToken(),
  });
}

export async function createSuperAdminOlympiad(
  payload: Record<string, unknown>
): Promise<SuperAdminOlympiadRecord> {
  return apiRequest<SuperAdminOlympiadRecord>("/api/super-admin/olympiads", {
    method: "POST",
    token: requireToken(),
    body: payload,
  });
}

export async function updateSuperAdminOlympiadStatus(
  id: string,
  status: "Active" | "Upcoming" | "Completed"
): Promise<{ id: string; status: "Active" | "Upcoming" | "Completed" }> {
  return apiRequest<{ id: string; status: "Active" | "Upcoming" | "Completed" }>(
    `/api/super-admin/olympiads/${encodeURIComponent(id)}/status`,
    {
      method: "PATCH",
      token: requireToken(),
      body: { status },
    }
  );
}

export interface SuperAdminResultsResponse {
  allStudents: any[];
  registeredStudents: any[];
  rankSheet: any[];
  meritList: any[];
  publishedResults: any[];
}

export async function getSuperAdminResults(): Promise<SuperAdminResultsResponse> {
  return apiRequest<SuperAdminResultsResponse>("/api/super-admin/results", {
    method: "GET",
    token: requireToken(),
  });
}

export async function getSuperAdminSettings(): Promise<SuperAdminSettingsResponse> {
  return apiRequest<SuperAdminSettingsResponse>("/api/super-admin/settings", {
    method: "GET",
    token: requireToken(),
  });
}

export async function updateSuperAdminSettings(
  payload: Record<string, unknown>
): Promise<SuperAdminSettingsResponse> {
  return apiRequest<SuperAdminSettingsResponse>("/api/super-admin/settings", {
    method: "PATCH",
    token: requireToken(),
    body: payload,
  });
}
