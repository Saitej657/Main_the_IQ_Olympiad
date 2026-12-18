export { apiRequest } from "./client";
export { ApiError } from "./types";
export type { ApiErrorResponse, ApiSuccessResponse } from "./types";
export {
  getAuthMe,
  getSuperAdminStatus,
  loginStudent,
  loginSuperAdmin,
  loginWithPassword,
  registerSchool,
  registerStudent,
  registerSuperAdmin,
  sendOtp,
  verifyOtp,
} from "./services/auth.service";
export { getSchoolByCode, searchSchools } from "./services/schools.service";
export {
  getConsentByToken,
  getMyConsent,
  sendConsentLink,
  submitConsentDecision,
} from "./services/consents.service";
export type {
  ConsentAction,
  ConsentNotice,
  ConsentState,
  PublicConsent,
  SendConsentLinkResponse,
  StudentConsent,
} from "./services/consents.service";
export {
  getStudentMe,
  getStudentProfile,
  patchStudentProfile,
  resolveApiAssetUrl,
  uploadStudentProfilePhoto,
} from "./services/students.service";
export {
  getApprovedQuestions,
  getDemoExamQuestions,
  getLiveExamQuestions,
  getMyDemoExamResults,
  recordLiveExamAcknowledgement,
  saveLiveExamAnswers,
  submitDemoExamAnswers,
} from "./services/questions.service";
export type {
  ApprovedQuestionsQuery,
  DemoExamAnswerPayload,
  DemoExamQuestionReview,
  DemoExamQuestionsResponse,
  DemoExamResult,
  DemoExamSectionScore,
  StoredDemoExamResultSummary,
  StudentQuestion,
  StudentQuestionOption,
} from "./services/questions.service";
export type {
  GuardianRelation,
  PasswordLoginResponse,
  RegisterSchoolRequest,
  RegisterSchoolResponse,
  RegisterStudentGuardianPayload,
  RegisterStudentRequest,
  RegisterStudentResponse,
  RegisterSuperAdminRequest,
  SchoolByCodeResponse,
  SchoolType,
  SendOtpRequest,
  SendOtpResponse,
  StudentClass,
  StudentLoginRequest,
  SuperAdminStatusResponse,
  VerifyOtpRequest,
  VerifyOtpResponse,
} from "./services/auth.types";
export type {
  StudentMeProfile,
  StudentMeResponse,
  StudentMeSchool,
  StudentMeUser,
  StudentProfileCompletion,
  StudentProfileGuardian,
  StudentProfileResponse,
  UpdateStudentProfileRequest,
  UploadStudentProfilePhotoResponse,
} from "./services/students.types";
export { GUARDIAN_RELATIONS, SCHOOL_TYPES, STUDENT_CLASSES } from "./services/auth.types";
