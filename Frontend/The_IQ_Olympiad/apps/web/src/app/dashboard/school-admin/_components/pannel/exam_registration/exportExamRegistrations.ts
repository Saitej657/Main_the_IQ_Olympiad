export interface ExamRegistrationExportRow {
  studentName: string;
  rollNumber: string;
  className: string;
  section: string;
  exam: string;
  registeredOn: string;
}

const FRAME_NAME = "exam-registration-export-frame";

function exportFrame(): HTMLIFrameElement {
  const existing = document.getElementById(FRAME_NAME);
  if (existing instanceof HTMLIFrameElement) return existing;
  const frame = document.createElement("iframe");
  frame.id = FRAME_NAME;
  frame.name = FRAME_NAME;
  frame.hidden = true;
  document.body.appendChild(frame);
  return frame;
}

/** Ask the server for the workbook and let the browser save the file response. */
export function downloadExamRegistrationWorkbook(options: {
  schoolName: string;
  academicYear: string;
  rows: ExamRegistrationExportRow[];
}): Promise<void> {
  const frame = exportFrame();
  const form = document.createElement("form");
  form.method = "POST";
  form.action = "/api/school-admin/exam-registrations/export";
  form.target = frame.name;
  form.acceptCharset = "UTF-8";

  const payload = document.createElement("input");
  payload.type = "hidden";
  payload.name = "payload";
  payload.value = JSON.stringify({
    schoolName: options.schoolName,
    academicYear: options.academicYear,
    rows: options.rows,
  });
  form.appendChild(payload);
  document.body.appendChild(form);
  form.submit();
  form.remove();
  return Promise.resolve();
}
