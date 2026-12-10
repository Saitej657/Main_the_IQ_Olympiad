import { apiRequest } from "../client";
import type {
  PasswordLoginResponse,
  RegisterSchoolRequest,
  RegisterSchoolResponse,
  RegisterStudentRequest,
  RegisterStudentResponse,
  RegisterSuperAdminRequest,
  SendOtpRequest,
  SendOtpResponse,
  StudentLoginRequest,
  SuperAdminStatusResponse,
  VerifyOtpRequest,
  VerifyOtpResponse,
} from "./auth.types";

export async function registerStudent(
  payload: RegisterStudentRequest,
  signal?: AbortSignal
): Promise<RegisterStudentResponse> {
  return apiRequest<RegisterStudentResponse>("/api/auth/register/student", {
    method: "POST",
    body: payload,
    signal,
  });
}

export async function registerSchool(
  payload: RegisterSchoolRequest,
  signal?: AbortSignal
): Promise<RegisterSchoolResponse> {
  return apiRequest<RegisterSchoolResponse>("/api/auth/register/school", {
    method: "POST",
    body: payload,
    signal,
  });
}

export async function sendOtp(
  payload: SendOtpRequest,
  signal?: AbortSignal
): Promise<SendOtpResponse> {
  return apiRequest<SendOtpResponse>("/api/auth/otp/send", {
    method: "POST",
    body: payload,
    signal,
  });
}

export async function verifyOtp(
  payload: VerifyOtpRequest,
  signal?: AbortSignal
): Promise<VerifyOtpResponse> {
  return apiRequest<VerifyOtpResponse>("/api/auth/otp/verify", {
    method: "POST",
    body: payload,
    signal,
  });
}

export async function loginStudent(
  payload: StudentLoginRequest,
  signal?: AbortSignal
): Promise<SendOtpResponse> {
  return apiRequest<SendOtpResponse>("/api/auth/login/student", {
    method: "POST",
    body: payload,
    signal,
  });
}

export async function loginWithPassword(
  payload: { email: string; password: string },
  signal?: AbortSignal
): Promise<PasswordLoginResponse> {
  return apiRequest<PasswordLoginResponse>("/api/auth/login", {
    method: "POST",
    body: payload,
    signal,
  });
}

export async function loginSuperAdmin(
  payload: { email: string; password: string },
  signal?: AbortSignal
): Promise<PasswordLoginResponse> {
  return apiRequest<PasswordLoginResponse>("/api/auth/login/super-admin", {
    method: "POST",
    body: payload,
    signal,
  });
}

export async function getSuperAdminStatus(
  signal?: AbortSignal
): Promise<SuperAdminStatusResponse> {
  return apiRequest<SuperAdminStatusResponse>("/api/auth/super-admin/status", {
    method: "GET",
    signal,
  });
}

export async function registerSuperAdmin(
  payload: RegisterSuperAdminRequest,
  signal?: AbortSignal
): Promise<PasswordLoginResponse> {
  return apiRequest<PasswordLoginResponse>("/api/auth/register/super-admin", {
    method: "POST",
    body: payload,
    signal,
  });
}

export async function getAuthMe(
  token: string,
  signal?: AbortSignal
): Promise<{
  user: {
    id: string;
    email: string;
    name: string;
    roles: string[];
    phone?: string;
    isActive: boolean;
  };
}> {
  return apiRequest("/api/auth/me", {
    method: "GET",
    token,
    signal,
  });
}

export async function changePassword(
  payload: { currentPassword: string; newPassword: string },
  token: string,
  signal?: AbortSignal
): Promise<{ message: string }> {
  return apiRequest<{ message: string }>("/api/auth/password/change", {
    method: "POST",
    body: payload,
    token,
    signal,
  });
}
