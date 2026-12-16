import type { SchoolAdminStudentPayload } from "@/lib/api/services/school-admin.service";
import type { StudentRecord } from "@/app/dashboard/school-admin/_components/pannel/students/types";
import { normalizeClassName } from "@/app/dashboard/school-admin/_components/pannel/add_student/options";

export interface BulkRowError {
  row: number;
  studentName: string;
  reasons: string[];
}

export interface ParsedStudentSheet {
  validRows: SchoolAdminStudentPayload[];
  errors: BulkRowError[];
  totalRows: number;
}

interface ColumnDef {
  key: keyof SchoolAdminStudentPayload;
  header: string;
  width: number;
  sample: string;
  textFormat?: boolean;
}

const COLUMNS: ColumnDef[] = [
  { key: "studentName", header: "Student Name *", width: 24, sample: "Aarav Sharma" },
  { key: "gender", header: "Gender *", width: 12, sample: "Male" },
  { key: "dob", header: "Date of Birth * (YYYY-MM-DD)", width: 26, sample: "2011-05-14", textFormat: true },
  { key: "admissionNo", header: "Admission No *", width: 18, sample: "ADM2026001", textFormat: true },
  { key: "aadharNumber", header: "Aadhar Number * (12 digits)", width: 26, sample: "123456789012", textFormat: true },
  { key: "bloodGroup", header: "Blood Group", width: 14, sample: "O+" },
  { key: "className", header: "Class * (e.g. Class 1 - 12)", width: 24, sample: "Class 9" },
  { key: "section", header: "Section *", width: 12, sample: "A" },
  { key: "academicYear", header: "Academic Year *", width: 18, sample: "2026-27", textFormat: true },
  { key: "rollNumber", header: "Roll Number *", width: 16, sample: "101", textFormat: true },
  { key: "phone", header: "Phone", width: 16, sample: "9876543210", textFormat: true },
  { key: "email", header: "Email", width: 26, sample: "aarav@example.com" },
  { key: "guardianName", header: "Guardian Name *", width: 22, sample: "Rajesh Sharma" },
  { key: "relationship", header: "Relationship *", width: 16, sample: "Father" },
  { key: "guardianPhone", header: "Guardian Phone *", width: 18, sample: "9876543211", textFormat: true },
  { key: "guardianEmail", header: "Guardian Email", width: 26, sample: "rajesh@example.com" },
  { key: "address", header: "Address *", width: 32, sample: "12 MG Road, Bengaluru" },
  { key: "hasDevice", header: "Has Laptop Mobile Tab (Yes/No)", width: 28, sample: "Yes" },
  { key: "deviceTypes", header: "Device Types (Laptop, Mobile, Tab)", width: 32, sample: "Laptop, Mobile" },
];

const HEADER_ALIASES: Record<string, keyof SchoolAdminStudentPayload> = {
  studentname: "studentName",
  name: "studentName",
  fullname: "studentName",
  gender: "gender",
  dob: "dob",
  dateofbirth: "dob",
  dateofbirthyyyymmdd: "dob",
  admissionno: "admissionNo",
  admissionnumber: "admissionNo",
  aadharnumber: "aadharNumber",
  aadhaarnumber: "aadharNumber",
  aadhar: "aadharNumber",
  aadhaar: "aadharNumber",
  aadharnumber12digits: "aadharNumber",
  bloodgroup: "bloodGroup",
  class: "className",
  classname: "className",
  classegclass112: "className",
  section: "section",
  academicyear: "academicYear",
  rollnumber: "rollNumber",
  rollno: "rollNumber",
  phone: "phone",
  phonenumber: "phone",
  email: "email",
  guardianname: "guardianName",
  relationship: "relationship",
  relation: "relationship",
  guardianphone: "guardianPhone",
  guardianphonenumber: "guardianPhone",
  guardianemail: "guardianEmail",
  address: "address",
  hasdevice: "hasDevice",
  haslaptopmobiletab: "hasDevice",
  haslaptopmobiletabyesno: "hasDevice",
  doyouhavelaptopmobileortab: "hasDevice",
  devicetypes: "deviceTypes",
  devicetype: "deviceTypes",
  devices: "deviceTypes",
  devicetypeslaptopmobiletab: "deviceTypes",
};

function normalizeHeader(raw: string): string {
  return raw.toLowerCase().replace(/[^a-z0-9]/g, "");
}

function formatExcelDate(value: unknown): string {
  if (value instanceof Date && !Number.isNaN(value.getTime())) {
    const year = value.getUTCFullYear();
    const month = String(value.getUTCMonth() + 1).padStart(2, "0");
    const day = String(value.getUTCDate()).padStart(2, "0");
    return `${year}-${month}-${day}`;
  }
  if (typeof value === "number" && value > 1000 && value < 100000) {
    // Excel serial date epoch (1899-12-30 UTC)
    const utcMs = Date.UTC(1899, 11, 30) + Math.round(value) * 86400000;
    const d = new Date(utcMs);
    if (!Number.isNaN(d.getTime())) {
      return d.toISOString().slice(0, 10);
    }
  }
  const str = String(value ?? "").trim();
  if (!str) return "";
  const ddmmyyyy = /^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$/.exec(str);
  if (ddmmyyyy) {
    const [, dd, mm, yyyy] = ddmmyyyy;
    return `${yyyy}-${mm.padStart(2, "0")}-${dd.padStart(2, "0")}`;
  }
  return str;
}

function extractCellValue(raw: unknown): unknown {
  if (raw == null) return "";
  if (typeof raw === "object" && !(raw instanceof Date)) {
    const obj = raw as Record<string, unknown>;
    if ("result" in obj && obj.result !== undefined) return obj.result;
    if ("text" in obj && typeof obj.text === "string") return obj.text;
    if ("richText" in obj && Array.isArray(obj.richText)) {
      return obj.richText
        .map((part) => (part && typeof part === "object" ? String((part as { text?: unknown }).text ?? "") : ""))
        .join("");
    }
  }
  return raw;
}

function parseCsvLine(line: string): string[] {
  const cells: string[] = [];
  let current = "";
  let inQuotes = false;

  for (let i = 0; i < line.length; i += 1) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        current += '"';
        i += 1;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === "," && !inQuotes) {
      cells.push(current.trim());
      current = "";
    } else {
      current += ch;
    }
  }
  cells.push(current.trim());
  return cells;
}

async function readMatrixFromFile(file: File): Promise<unknown[][]> {
  const lowerName = file.name.toLowerCase();
  if (lowerName.endsWith(".csv")) {
    const text = await file.text();
    return text
      .replace(/^\uFEFF/, "")
      .split(/\r?\n/)
      .filter((line) => line.trim().length > 0)
      .map(parseCsvLine);
  }

  const ExcelJS = (await import("exceljs")).default;
  const workbook = new ExcelJS.Workbook();
  const buffer = await file.arrayBuffer();
  await workbook.xlsx.load(buffer);

  const worksheet = workbook.worksheets[0];
  if (!worksheet) {
    return [];
  }

  const rows: unknown[][] = [];
  worksheet.eachRow({ includeEmpty: false }, (row) => {
    const values = Array.isArray(row.values) ? row.values.slice(1) : [];
    rows.push(values.map(extractCellValue));
  });
  return rows;
}

function normalizeHasDevice(raw: string): string {
  const lower = raw.trim().toLowerCase();
  if (!lower) return "";
  if (lower === "yes" || lower === "y" || lower === "true") return "Yes";
  if (lower === "no" || lower === "n" || lower === "false") return "No";
  return raw.trim();
}

function normalizeDeviceTypes(raw: unknown, hasDevice: string): string[] {
  if (hasDevice === "No") return [];
  const text = String(raw ?? "").trim();
  if (!text) return [];
  const allowed = new Map([
    ["laptop", "Laptop"],
    ["mobile", "Mobile"],
    ["tab", "Tab"],
    ["tablet", "Tab"],
  ]);
  const set = new Set<string>();
  text.split(/[,;/|]+/).forEach((part) => {
    const key = part.trim().toLowerCase();
    const mapped = allowed.get(key);
    if (mapped) set.add(mapped);
  });
  return Array.from(set);
}

function validateAndBuildRow(
  rawRow: Record<string, unknown>,
  rowNum: number,
  seenAdmissions: Set<string>
): { payload?: SchoolAdminStudentPayload; error?: BulkRowError } {
  const studentName = String(rawRow.studentName ?? "").trim();
  const gender = String(rawRow.gender ?? "").trim() || "Male";
  const dob = formatExcelDate(rawRow.dob);
  const admissionNo = String(rawRow.admissionNo ?? "").trim();
  const aadharNumber = String(rawRow.aadharNumber ?? "").replace(/\D/g, "");
  const bloodGroup = String(rawRow.bloodGroup ?? "").trim();
  const className = normalizeClassName(rawRow.className);
  const section = String(rawRow.section ?? "").trim();
  const academicYear = String(rawRow.academicYear ?? "").trim();
  const rollNumber = String(rawRow.rollNumber ?? "").trim();
  const phone = String(rawRow.phone ?? "").trim();
  const email = String(rawRow.email ?? "").trim();
  const guardianName = String(rawRow.guardianName ?? "").trim();
  const relationship = String(rawRow.relationship ?? "").trim();
  const guardianPhone = String(rawRow.guardianPhone ?? "").trim();
  const guardianEmail = String(rawRow.guardianEmail ?? "").trim();
  const address = String(rawRow.address ?? "").trim();
  const hasDevice = normalizeHasDevice(String(rawRow.hasDevice ?? ""));
  const deviceTypes = normalizeDeviceTypes(rawRow.deviceTypes, hasDevice);

  const reasons: string[] = [];
  if (!studentName) reasons.push("Student Name is required");
  if (!dob) reasons.push("Date of Birth is required");
  if (!admissionNo) reasons.push("Admission No is required");
  if (!/^\d{12}$/.test(aadharNumber)) {
    reasons.push("Aadhar Number must be 12 digits");
  }
  if (!className) reasons.push("Class is required");
  if (!section) reasons.push("Section is required");
  if (!academicYear) reasons.push("Academic Year is required");
  if (!rollNumber) reasons.push("Roll Number is required");
  if (!guardianName) reasons.push("Guardian Name is required");
  if (!relationship) reasons.push("Relationship is required");
  if (!guardianPhone) reasons.push("Guardian Phone is required");
  if (!address) reasons.push("Address is required");

  if (admissionNo) {
    const key = admissionNo.toLowerCase();
    if (seenAdmissions.has(key)) {
      reasons.push(`Duplicate Admission No "${admissionNo}" in file`);
    } else {
      seenAdmissions.add(key);
    }
  }

  if (reasons.length > 0) {
    return {
      error: {
        row: rowNum,
        studentName: studentName || "(Blank)",
        reasons,
      },
    };
  }

  return {
    payload: {
      studentName,
      gender,
      dob,
      admissionNo,
      aadharNumber,
      bloodGroup,
      className,
      section,
      academicYear,
      rollNumber,
      phone,
      email,
      guardianName,
      relationship,
      guardianPhone,
      guardianEmail,
      address,
      hasDevice,
      deviceTypes,
      status: "Active",
      isRegistered: true,
    },
  };
}

export async function parseStudentSpreadsheet(file: File): Promise<ParsedStudentSheet> {
  const matrix = await readMatrixFromFile(file);
  if (matrix.length < 2) {
    return { validRows: [], errors: [], totalRows: 0 };
  }

  const headerRow = matrix[0].map((cell) => normalizeHeader(String(cell ?? "")));
  const colToField = new Map<number, keyof SchoolAdminStudentPayload>();
  headerRow.forEach((normalized, idx) => {
    const mapped = HEADER_ALIASES[normalized];
    if (mapped) {
      colToField.set(idx, mapped);
    }
  });

  if (!Array.from(colToField.values()).includes("studentName")) {
    throw new Error(
      "Could not recognize column headers. Please download and use the sample Excel template."
    );
  }

  const validRows: SchoolAdminStudentPayload[] = [];
  const errors: BulkRowError[] = [];
  const seenAdmissions = new Set<string>();
  let totalRows = 0;

  for (let i = 1; i < matrix.length; i += 1) {
    const rowCells = matrix[i];
    const hasContent = rowCells.some((cell) => String(cell ?? "").trim() !== "");
    if (!hasContent) continue;

    totalRows += 1;
    const rawObj: Record<string, unknown> = {};
    colToField.forEach((fieldKey, colIdx) => {
      rawObj[fieldKey] = rowCells[colIdx];
    });

    const { payload, error } = validateAndBuildRow(rawObj, i + 1, seenAdmissions);
    if (error) {
      errors.push(error);
    } else if (payload) {
      validRows.push(payload);
    }
  }

  return { validRows, errors, totalRows };
}

async function createStyledWorkbook(
  columns: Array<{ key: string; header: string; width: number; textFormat?: boolean }>,
  rows: Array<Record<string, string>>
) {
  const ExcelJS = (await import("exceljs")).default;
  const workbook = new ExcelJS.Workbook();
  const sheet = workbook.addWorksheet("Students");

  sheet.columns = columns.map((col) => ({
    header: col.header,
    key: col.key,
    width: col.width,
  }));

  const headerRow = sheet.getRow(1);
  headerRow.font = { bold: true, color: { argb: "FFFFFFFF" }, size: 11 };
  headerRow.fill = {
    type: "pattern",
    pattern: "solid",
    fgColor: { argb: "FF6332EC" },
  };
  headerRow.alignment = { vertical: "middle", horizontal: "left" };
  headerRow.height = 24;

  rows.forEach((row) => {
    sheet.addRow(row);
  });

  // Format sensitive numeric/date columns as text so Excel preserves leading zeros & 12-digit Aadhaar.
  columns.forEach((col, index) => {
    if (col.textFormat) {
      sheet.getColumn(index + 1).numFmt = "@";
    }
  });

  return workbook;
}

async function downloadWorkbook(
  workbook: Awaited<ReturnType<typeof createStyledWorkbook>>,
  filename: string
): Promise<void> {
  const buffer = await workbook.xlsx.writeBuffer();
  const blob = new Blob([buffer], {
    type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export async function downloadStudentTemplate(): Promise<void> {
  const sampleRowData: Record<string, string> = {};
  COLUMNS.forEach((col) => {
    sampleRowData[col.key] = col.sample;
  });

  const workbook = await createStyledWorkbook(COLUMNS, [sampleRowData]);
  await downloadWorkbook(workbook, "student_bulk_upload_template.xlsx");
}

export async function exportStudentsToExcel(
  students: StudentRecord[],
  filename = "students_export.xlsx"
): Promise<void> {
  const exportColumns = [
    ...COLUMNS.map((col) => ({
      ...col,
      header: col.header
        .replace(/\s*\*\s*/g, " ")
        .replace(/\s*\([^)]*\)\s*/g, " ")
        .trim(),
    })),
    { key: "scoreDisplay", header: "Score", width: 16 },
    { key: "status", header: "Status", width: 12 },
  ];

  const rows = students.map((student) => ({
    studentName: student.name || "",
    gender: student.gender || "",
    dob: student.dob || "",
    admissionNo: student.admissionNo || "",
    aadharNumber: student.aadharNumber || "",
    bloodGroup: student.bloodGroup || "",
    className: student.className || "",
    section: student.section || "",
    academicYear: student.academicYear || "",
    rollNumber: student.rollNumber || "",
    phone: student.phone || "",
    email: student.email || "",
    guardianName: student.guardianName || "",
    relationship: student.relationship || "",
    guardianPhone: student.guardianPhone || "",
    guardianEmail: student.guardianEmail || "",
    address: student.address || "",
    hasDevice: student.hasDevice || "",
    deviceTypes: (student.deviceTypes ?? []).join(", "),
    scoreDisplay: student.scoreDisplay || "Not Attempted",
    status: student.status || "Active",
  }));

  const workbook = await createStyledWorkbook(exportColumns, rows);
  await downloadWorkbook(workbook, filename);
}
