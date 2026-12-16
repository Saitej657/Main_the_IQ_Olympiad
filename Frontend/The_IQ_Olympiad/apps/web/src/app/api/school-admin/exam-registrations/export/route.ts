import { access, readFile } from "fs/promises";
import path from "path";
import ExcelJS from "exceljs";
import { NextResponse } from "next/server";
import { examRegistrationFileName } from "@/lib/examRegistrationFileName";

export const runtime = "nodejs";

interface ExportRow {
  studentName: string;
  rollNumber: string;
  className: string;
  section: string;
  exam: string;
  registeredOn: string;
}

const TEMPLATE_COLUMNS = {
  "s.no": "serial",
  "student name": "studentName",
  "roll number": "rollNumber",
  class: "className",
  section: "section",
  exam: "exam",
  "registered on": "registeredOn",
} as const;

type TemplateField = (typeof TEMPLATE_COLUMNS)[keyof typeof TEMPLATE_COLUMNS];

const MAX_ROWS = 5000;

function headerKey(value: unknown): string {
  if (value && typeof value === "object" && "richText" in value) {
    const richText = (value as { richText?: Array<{ text?: string }> }).richText ?? [];
    return richText
      .map((part) => part.text ?? "")
      .join("")
      .trim()
      .toLowerCase()
      .replace(/\s+/g, " ");
  }
  return String(value ?? "")
    .trim()
    .toLowerCase()
    .replace(/\s+/g, " ");
}

function text(value: unknown, max = 200): string {
  return String(value ?? "").replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, "").slice(0, max);
}

function parseRegistrationDate(value: string): Date | null {
  const trimmed = value.trim();
  if (!trimmed || trimmed === "-" || trimmed === "—") return null;
  const iso = trimmed.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (iso) return new Date(Number(iso[1]), Number(iso[2]) - 1, Number(iso[3]));
  const dayMonthYear = trimmed.match(/^(\d{1,2})[/. -](\d{1,2})[/. -](\d{4})/);
  if (dayMonthYear) {
    return new Date(Number(dayMonthYear[3]), Number(dayMonthYear[2]) - 1, Number(dayMonthYear[1]));
  }
  if (!/\d{4}/.test(trimmed)) return null;
  const parsed = new Date(trimmed);
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

function registeredOnValue(value: string): Date | string {
  const parsed = parseRegistrationDate(value);
  if (!parsed) return value.trim();
  return new Date(Date.UTC(parsed.getFullYear(), parsed.getMonth(), parsed.getDate()));
}

async function templatePath(): Promise<string> {
  const candidates = [
    path.join(process.cwd(), "public", "templates", "exam_registration_template.xlsx"),
    path.join(process.cwd(), "apps", "web", "public", "templates", "exam_registration_template.xlsx"),
  ];
  for (const candidate of candidates) {
    try {
      await access(candidate);
      return candidate;
    } catch {
      // Try the next location. The dev server cwd is the web app; a monorepo root is the fallback.
    }
  }
  throw new Error("Exam registration template could not be loaded");
}

function asRows(value: unknown): ExportRow[] {
  if (!Array.isArray(value)) return [];
  return value.slice(0, MAX_ROWS).map((row) => {
    const record = row && typeof row === "object" ? (row as Record<string, unknown>) : {};
    return {
      studentName: text(record.studentName),
      rollNumber: text(record.rollNumber, 40),
      className: text(record.className, 40),
      section: text(record.section, 40),
      exam: text(record.exam),
      registeredOn: text(record.registeredOn, 40),
    };
  });
}

export async function POST(request: Request) {
  try {
    const contentType = request.headers.get("content-type") ?? "";
    const payload = contentType.includes("application/json")
      ? await request.json()
      : JSON.parse(String((await request.formData()).get("payload") ?? "{}"));
    const body = payload && typeof payload === "object" ? (payload as Record<string, unknown>) : {};
    const schoolName = text(body.schoolName, 120);
    const academicYear = text(body.academicYear, 20);
    const rows = asRows(body.rows);

    const workbook = new ExcelJS.Workbook();
    await workbook.xlsx.load(await readFile(await templatePath()));
    const sheet = workbook.worksheets[0];
    if (!sheet) throw new Error("Exam registration template has no sheet");

    const columns = new Map<string, number>();
    sheet.getRow(1).eachCell((cell, columnNumber) => {
      const key = headerKey(cell.value);
      if (key) columns.set(key, columnNumber);
    });
    for (const header of Object.keys(TEMPLATE_COLUMNS)) {
      if (!columns.has(header)) {
        throw new Error(`Exam registration template is missing the "${header}" column`);
      }
    }

    rows.forEach((row, index) => {
      const excelRow = sheet.getRow(index + 2);
      const values: Record<TemplateField, string | number | Date> = {
        serial: index + 1,
        studentName: row.studentName,
        rollNumber: row.rollNumber,
        className: row.className,
        section: row.section,
        exam: row.exam,
        registeredOn: registeredOnValue(row.registeredOn),
      };
      for (const [header, field] of Object.entries(TEMPLATE_COLUMNS) as Array<[string, TemplateField]>) {
        const columnNumber = columns.get(header);
        if (!columnNumber) continue;
        const cell = excelRow.getCell(columnNumber);
        const value = values[field];
        if (field === "registeredOn" && value instanceof Date) {
          cell.value = value;
          cell.numFmt = "dd-mm-yyyy";
        } else if (field === "rollNumber") {
          cell.value = String(value ?? "");
          cell.numFmt = "@";
        } else if (field === "serial") {
          cell.value = Number(value);
        } else {
          cell.value = String(value ?? "");
        }
      }
    });

    (sheet as unknown as { _rows: unknown[] })._rows.length = rows.length + 1;
    const fileName = examRegistrationFileName(schoolName, academicYear);
    const buffer = Buffer.from(await workbook.xlsx.writeBuffer());

    return new NextResponse(buffer, {
      headers: {
        "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "Content-Disposition": `attachment; filename="${fileName}"`,
        "Cache-Control": "no-store",
      },
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : "The Excel file could not be created";
    return NextResponse.json({ message }, { status: 500 });
  }
}
