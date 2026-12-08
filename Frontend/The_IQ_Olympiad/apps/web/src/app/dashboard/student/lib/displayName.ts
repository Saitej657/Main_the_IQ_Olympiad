/** Neutral label shown when the account has no usable name. Never a real person's name. */
export const FALLBACK_STUDENT_NAME = "Student";

/**
 * Name to display for a student: the real name from the API, trimmed, or a
 * neutral placeholder when it is blank.
 */
export function getStudentDisplayName(name?: string | null): string {
  const trimmed = name?.trim();
  return trimmed ? trimmed : FALLBACK_STUDENT_NAME;
}
