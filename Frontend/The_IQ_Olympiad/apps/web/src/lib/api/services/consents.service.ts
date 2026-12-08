import { apiRequest } from "../client";

export type ConsentState =
  | "NOT_REQUIRED"
  | "NONE"
  | "PENDING"
  | "GRANTED"
  | "DECLINED"
  | "WITHDRAWN"
  | "EXPIRED";

export type StudentConsent = {
  required: boolean;
  status: ConsentState;
  canSendLink: boolean;
  blockedReason: string | null;
  grantedAt: string | null;
  noticeVersion: string;
  guardian: {
    name: string;
    phone: string | null;
    email: string | null;
  } | null;
};

export type SendConsentLinkResponse = {
  expiresAt: string;
  sentTo: { phone: string | null; email: string | null };
  /** Only returned by non-production servers. */
  debugLink?: string;
};

export type ConsentNotice = {
  version: string;
  controller: string;
  purposes: string[];
  dataCollected: string[];
  commitments: string[];
  rights: string[];
  contactEmail: string | null;
};

export type ConsentAction = "GRANT" | "DECLINE" | "WITHDRAW";

export type PublicConsent = {
  status: "PENDING" | "GRANTED" | "DECLINED" | "WITHDRAWN";
  studentFirstName: string;
  schoolName: string | null;
  guardianName: string;
  guardianRelation: string;
  expiresAt: string;
  grantedAt: string | null;
  notice: ConsentNotice;
  availableActions: ConsentAction[];
};

/** GET /api/students/me/consent — STUDENT only. */
export function getMyConsent(
  token: string,
  signal?: AbortSignal
): Promise<StudentConsent> {
  return apiRequest<StudentConsent>("/api/students/me/consent", {
    method: "GET",
    token,
    signal,
  });
}

/** POST /api/students/me/consent/send-link — STUDENT only. */
export function sendConsentLink(
  token: string,
  signal?: AbortSignal
): Promise<SendConsentLinkResponse> {
  return apiRequest<SendConsentLinkResponse>(
    "/api/students/me/consent/send-link",
    { method: "POST", token, signal }
  );
}

/** GET /api/consents/:token — public; the link token is the credential. */
export function getConsentByToken(
  linkToken: string,
  signal?: AbortSignal
): Promise<PublicConsent> {
  return apiRequest<PublicConsent>(
    `/api/consents/${encodeURIComponent(linkToken)}`,
    { method: "GET", signal }
  );
}

/** POST /api/consents/:token/decision — public. */
export function submitConsentDecision(
  linkToken: string,
  action: ConsentAction,
  confirmGuardian?: boolean,
  signal?: AbortSignal
): Promise<PublicConsent> {
  return apiRequest<PublicConsent>(
    `/api/consents/${encodeURIComponent(linkToken)}/decision`,
    {
      method: "POST",
      body: { action, ...(confirmGuardian ? { confirmGuardian } : {}) },
      signal,
    }
  );
}
