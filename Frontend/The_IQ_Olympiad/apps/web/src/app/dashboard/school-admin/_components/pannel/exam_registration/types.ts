export type RegistrationStatus = "Registered" | "Pending" | "Closed" | "Cancelled";

export type ExamFilterChoice = "all" | "cognitive" | "math" | "science" | "custom";

export const EXAM_FILTER_OPTIONS: Array<{ value: Exclude<ExamFilterChoice, "custom">; label: string }> = [
  { value: "all", label: "All exams" },
  { value: "cognitive", label: "Cognitive abilities" },
  { value: "math", label: "Mathematics" },
  { value: "science", label: "Science" },
];

/** Matches a registration or school exam to the exam dropdown, including a typed custom name. */
export function examMatchesSelection(
  examName: string,
  subject: string | undefined,
  choice: ExamFilterChoice,
  customName: string,
): boolean {
  if (choice === "all") return true;
  const blob = `${examName} ${subject ?? ""}`.toLowerCase();
  if (choice === "cognitive") return blob.includes("cognitive");
  if (choice === "math") return blob.includes("math");
  if (choice === "science") return blob.includes("science");
  const query = customName.trim().toLowerCase();
  if (!query) return false;
  return blob.includes(query);
}

/** Label shown in the Exam column for the active exam dropdown. */
export function examColumnLabel(
  examName: string,
  subject: string | undefined,
  choice: ExamFilterChoice,
  customName: string,
): string {
  if (choice === "cognitive") return "Cognitive abilities";
  if (choice === "math") return "Mathematics";
  if (choice === "science") return "Science";
  if (choice === "custom") return customName.trim() || examName.trim();
  const blob = `${examName} ${subject ?? ""}`.toLowerCase();
  if (blob.includes("math")) return "Mathematics";
  if (blob.includes("science") || blob.includes("nso")) return "Science";
  if (blob.includes("cognitive")) return "Cognitive abilities";
  return examName.trim();
}

/** Section stored as A, B, or C is shown as Section A. */
export function sectionColumnLabel(section: string | undefined): string {
  const trimmed = section?.trim() ?? "";
  if (!trimmed) return "—";
  if (/^[A-Za-z]$/.test(trimmed)) return `Section ${trimmed.toUpperCase()}`;
  return trimmed;
}

export interface ExamRegistrationRecord {
  id: string;
  studentId: string;
  studentName: string;
  className: string;
  section: string;
  examName: string;
  examSubject: string;
  schedule: string;
  registrationDate: string;
  academicYear: string;
  status: RegistrationStatus;
  avatarBg: string;
  avatarUrl?: string;
}
