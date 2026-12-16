export interface RegisteredClassStat {
  classNumber: number;
  label: string;
  registeredStudents: number;
}

export interface ClassResultStat {
  classNumber: number;
  label: string;
  appeared: number;
  qualified: number;
  averageScore: number;
  passRate: number;
}

export interface ResultsSummary {
  appeared: number;
  qualified: number;
  passRate: number;
  averageScore: number;
}

/** Accepts 8, 8th, or "8th Class" and returns 1–12. */
export function classNumberFromCustom(raw: string): number | null {
  const match = raw.trim().match(/^(\d{1,2})/);
  if (!match) return null;
  const classNumber = Number(match[1]);
  return classNumber >= 1 && classNumber <= 12 ? classNumber : null;
}

export function classOrdinal(classNumber: number): string {
  const mod100 = classNumber % 100;
  const suffix =
    mod100 >= 11 && mod100 <= 13
      ? "th"
      : classNumber % 10 === 1
        ? "st"
        : classNumber % 10 === 2
          ? "nd"
          : classNumber % 10 === 3
            ? "rd"
            : "th";
  return `${classNumber}${suffix}`;
}

export function emptyRegisteredByClass(): RegisteredClassStat[] {
  return Array.from({ length: 12 }, (_, index) => {
    const classNumber = index + 1;
    return {
      classNumber,
      label: classOrdinal(classNumber),
      registeredStudents: 0,
    };
  });
}

export function emptyResultsByClass(): ClassResultStat[] {
  return Array.from({ length: 12 }, (_, index) => {
    const classNumber = index + 1;
    return {
      classNumber,
      label: classOrdinal(classNumber),
      appeared: 0,
      qualified: 0,
      averageScore: 0,
      passRate: 0,
    };
  });
}

export const emptyResultsSummary: ResultsSummary = {
  appeared: 0,
  qualified: 0,
  passRate: 0,
  averageScore: 0,
};

export type SubjectPerformanceId = "math" | "science" | "cognitive";

export interface SubjectScoreStat {
  averageScore: number;
  passRate: number;
  studentCount: number;
}

export interface ClassSubjectPerformance {
  classNumber: number;
  label: string;
  subjects: Record<SubjectPerformanceId, SubjectScoreStat>;
}

function emptySubjectScore(): SubjectScoreStat {
  return { averageScore: 0, passRate: 0, studentCount: 0 };
}

export function emptySubjectPerformanceByClass(): ClassSubjectPerformance[] {
  return Array.from({ length: 12 }, (_, index) => {
    const classNumber = index + 1;
    return {
      classNumber,
      label: classOrdinal(classNumber),
      subjects: {
        math: emptySubjectScore(),
        science: emptySubjectScore(),
        cognitive: emptySubjectScore(),
      },
    };
  });
}
