/** ZPHS + 2026-27 becomes ZPHS_Exam_Registrations_2026-27.xlsx */
export function examRegistrationFileName(schoolName: string, academicYear: string): string {
  const school = schoolName
    .trim()
    .replace(/[\\/:*?"<>|]+/g, "")
    .replace(/\s+/g, "_")
    .replace(/_+/g, "_")
    .replace(/^_|_$/g, "");
  const year = academicYear.trim().replace(/[\\/:*?"<>|]+/g, "");
  return `${school || "School"}_Exam_Registrations_${year || "year"}.xlsx`;
}
