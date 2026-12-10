export type AuthScope = "student" | "super-admin" | "school-admin";

const LEGACY_KEY = "iqo_access_token";

const SCOPE_KEYS: Record<AuthScope, string> = {
  student: "iqo_access_token_student",
  "super-admin": "iqo_access_token_super_admin",
  "school-admin": "iqo_access_token_school_admin",
};

const REQUIRED_ROLE: Record<AuthScope, string> = {
  student: "STUDENT",
  "super-admin": "SUPER_ADMIN",
  "school-admin": "SCHOOL_ADMIN",
};

function readJwtPayload(token: string): { sub?: unknown; roles?: unknown } | null {
  try {
    const payloadPart = token.split(".")[1];
    if (!payloadPart) return null;
    const normalized = payloadPart.replace(/-/g, "+").replace(/_/g, "/");
    const json = globalThis.atob(normalized);
    return JSON.parse(json) as { sub?: unknown; roles?: unknown };
  } catch {
    return null;
  }
}

function readJwtRoles(token: string): string[] {
  const payload = readJwtPayload(token);
  return Array.isArray(payload?.roles) ? payload.roles.map(String) : [];
}

function readJwtSubject(token: string): string | null {
  const payload = readJwtPayload(token);
  return typeof payload?.sub === "string" && payload.sub.length > 0
    ? payload.sub
    : null;
}

const STUDENT_SESSION_CACHE_KEYS = [
  "iqo_completed_exam_results",
  "student_custom_avatar",
  "student_custom_name",
  "student_active_tab",
  "iq_demo_next_paper_set",
] as const;

/**
 * Remove all student-specific client-side cached data so a newly registered
 * or newly logged-in student never sees a previous student's details/results.
 */
export function clearStudentSessionCache(): void {
  if (typeof window === "undefined") {
    return;
  }

  for (const key of STUDENT_SESSION_CACHE_KEYS) {
    window.localStorage.removeItem(key);
  }

  try {
    const keysToRemove: string[] = [];
    for (let i = 0; i < window.localStorage.length; i++) {
      const key = window.localStorage.key(i);
      if (key && key.startsWith("iqo_exam_progress:")) {
        keysToRemove.push(key);
      }
    }
    for (const key of keysToRemove) {
      window.localStorage.removeItem(key);
    }
  } catch {
    // Ignore storage iteration issues
  }
}

function tokenMatchesScope(token: string, scope: AuthScope): boolean {
  return readJwtRoles(token).includes(REQUIRED_ROLE[scope]);
}

/**
 * Super Admin and student sessions must not share one token key.
 * Also reject leftover admin JWTs that would cause "Insufficient permissions"
 * on student profile/exam APIs.
 */
export function getAccessToken(scope: AuthScope = "student"): string | null {
  if (typeof window === "undefined") {
    return null;
  }

  const scoped = window.localStorage.getItem(SCOPE_KEYS[scope]);
  if (scoped) {
    if (tokenMatchesScope(scoped, scope)) {
      return scoped;
    }
    window.localStorage.removeItem(SCOPE_KEYS[scope]);
  }

  if (scope === "student") {
    const legacy = window.localStorage.getItem(LEGACY_KEY);
    if (legacy && tokenMatchesScope(legacy, "student")) {
      window.localStorage.setItem(SCOPE_KEYS.student, legacy);
      return legacy;
    }
    if (legacy) {
      // Stale admin/school token left in the old shared key.
      window.localStorage.removeItem(LEGACY_KEY);
    }
  }

  return null;
}

export function setAccessToken(token: string, scope: AuthScope = "student"): void {
  if (!tokenMatchesScope(token, scope)) {
    throw new Error(
      `Refusing to store a token without ${REQUIRED_ROLE[scope]} role for ${scope} scope`,
    );
  }

  if (scope === "student") {
    const previousToken = window.localStorage.getItem(SCOPE_KEYS.student);
    const previousSub = previousToken ? readJwtSubject(previousToken) : null;
    const nextSub = readJwtSubject(token);
    if (!previousSub || previousSub !== nextSub) {
      clearStudentSessionCache();
    }
  }

  window.localStorage.setItem(SCOPE_KEYS[scope], token);

  if (scope === "student") {
    window.localStorage.setItem(LEGACY_KEY, token);
  } else {
    // Keep student session intact; only drop the ambiguous legacy key.
    const legacy = window.localStorage.getItem(LEGACY_KEY);
    if (legacy && !tokenMatchesScope(legacy, "student")) {
      window.localStorage.removeItem(LEGACY_KEY);
    }
  }
}

export function clearAccessToken(scope?: AuthScope): void {
  if (typeof window === "undefined") {
    return;
  }

  if (scope) {
    window.localStorage.removeItem(SCOPE_KEYS[scope]);
    if (scope === "student") {
      window.localStorage.removeItem(LEGACY_KEY);
      clearStudentSessionCache();
    }
    return;
  }

  window.localStorage.removeItem(LEGACY_KEY);
  for (const key of Object.values(SCOPE_KEYS)) {
    window.localStorage.removeItem(key);
  }
  clearStudentSessionCache();
}
