"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Upload,
  X,
} from "lucide-react";
import {
  downloadStudentTemplate,
  parseStudentSpreadsheet,
  type ParsedStudentSheet,
} from "@/lib/excel/studentExcel";
import type { SchoolAdminStudentPayload } from "@/lib/api/services/school-admin.service";

interface BulkUploadStudentsModalProps {
  isOpen: boolean;
  isUploading: boolean;
  onClose: () => void;
  onUpload: (students: SchoolAdminStudentPayload[]) => Promise<void>;
}

export function BulkUploadStudentsModal({
  isOpen,
  isUploading,
  onClose,
  onUpload,
}: BulkUploadStudentsModalProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [fileName, setFileName] = useState("");
  const [isParsing, setIsParsing] = useState(false);
  const [parseError, setParseError] = useState<string | null>(null);
  const [parsed, setParsed] = useState<ParsedStudentSheet | null>(null);

  const resetState = () => {
    setFileName("");
    setParseError(null);
    setParsed(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && isOpen && !isUploading) {
        resetState();
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, isUploading, onClose]);

  if (!isOpen) return null;

  const handleFile = async (file: File) => {
    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".xlsx") && !lower.endsWith(".csv")) {
      setParseError("Please upload an .xlsx or .csv file.");
      setParsed(null);
      setFileName(file.name);
      return;
    }

    setFileName(file.name);
    setParseError(null);
    setIsParsing(true);
    try {
      const result = await parseStudentSpreadsheet(file);
      if (result.totalRows === 0) {
        setParseError("The selected file has no student rows.");
        setParsed(null);
      } else {
        setParsed(result);
      }
    } catch (err) {
      setParseError(err instanceof Error ? err.message : "Failed to read spreadsheet.");
      setParsed(null);
    } finally {
      setIsParsing(false);
    }
  };

  const handleClose = () => {
    if (isUploading) return;
    resetState();
    onClose();
  };

  const handleConfirmUpload = async () => {
    if (!parsed || parsed.validRows.length === 0 || isUploading) return;
    await onUpload(parsed.validRows);
    resetState();
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4 animate-in fade-in duration-200"
      onClick={handleClose}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="bg-white rounded-3xl p-6 sm:p-8 max-w-3xl w-full max-h-[90vh] overflow-y-auto shadow-2xl border border-slate-100 space-y-6"
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-4">
          <div>
            <h3 className="text-xl font-bold text-[#1E1B4B]">
              Bulk Upload Students (Excel / CSV)
            </h3>
            <p className="text-sm text-slate-500 mt-1">
              Download the template, fill student rows, and upload `.xlsx` or `.csv`.
            </p>
          </div>
          <button
            type="button"
            disabled={isUploading}
            onClick={handleClose}
            className="p-2 rounded-full bg-slate-100 text-slate-500 hover:bg-slate-200 hover:text-slate-800 transition-colors cursor-pointer disabled:opacity-50"
            aria-label="Close modal"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Download Template Banner */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-purple-50/70 border border-purple-200/80 rounded-2xl p-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-purple-100 text-[#6332ec] flex items-center justify-center shrink-0">
              <FileSpreadsheet className="w-5 h-5" />
            </div>
            <div>
              <p className="text-sm font-bold text-slate-900">
                Sample Excel Template
              </p>
              <p className="text-xs text-slate-600">
                Includes formatted columns so Aadhar numbers and dates stay accurate.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => void downloadStudentTemplate()}
            className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-white border border-purple-200 text-[#6332ec] hover:bg-purple-100/60 text-xs sm:text-sm font-bold transition-colors cursor-pointer shrink-0"
          >
            <Download className="w-4 h-4" />
            <span>Download Template</span>
          </button>
        </div>

        {/* File Picker / Dropzone */}
        <div>
          <input
            ref={fileInputRef}
            type="file"
            accept=".xlsx,.csv"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) void handleFile(file);
            }}
          />
          <div
            onClick={() => !isUploading && fileInputRef.current?.click()}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              const file = e.dataTransfer.files?.[0];
              if (file && !isUploading) void handleFile(file);
            }}
            className="border-2 border-dashed border-slate-300 hover:border-purple-400 bg-slate-50/70 hover:bg-purple-50/30 rounded-2xl p-6 text-center cursor-pointer transition-all"
          >
            <Upload className="w-8 h-8 text-[#6332ec] mx-auto mb-2" />
            <p className="text-sm font-bold text-slate-800">
              {isParsing
                ? "Reading spreadsheet..."
                : fileName
                ? `Selected: ${fileName}`
                : "Click to choose an Excel (.xlsx) or CSV (.csv) file, or drag and drop"}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Up to 1,000 students per upload
            </p>
          </div>
        </div>

        {/* Parse Error */}
        {parseError && (
          <div className="rounded-2xl bg-red-50 border border-red-200 p-4 flex items-start gap-2.5 text-sm text-red-700 font-medium">
            <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
            <span>{parseError}</span>
          </div>
        )}

        {/* Validation & Preview */}
        {parsed && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-3 text-xs sm:text-sm font-bold">
              <span className="px-3 py-1.5 rounded-full bg-slate-100 text-slate-700">
                Total Rows: {parsed.totalRows}
              </span>
              <span className="px-3 py-1.5 rounded-full bg-emerald-100 text-emerald-700 inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4" />
                Ready to Upload: {parsed.validRows.length}
              </span>
              {parsed.errors.length > 0 && (
                <span className="px-3 py-1.5 rounded-full bg-amber-100 text-amber-800 inline-flex items-center gap-1.5">
                  <AlertTriangle className="w-4 h-4" />
                  Skipped with Errors: {parsed.errors.length}
                </span>
              )}
            </div>

            {parsed.errors.length > 0 && (
              <div className="rounded-2xl bg-amber-50 border border-amber-200 p-4 space-y-1.5 max-h-40 overflow-y-auto">
                <p className="text-xs font-bold text-amber-900 uppercase tracking-wide">
                  Rows with validation errors (will be skipped)
                </p>
                {parsed.errors.map((err) => (
                  <p key={`${err.row}-${err.studentName}`} className="text-xs text-amber-800">
                    <span className="font-bold">
                      Row {err.row} ({err.studentName}):
                    </span>{" "}
                    {err.reasons.join(", ")}
                  </p>
                ))}
              </div>
            )}

            {parsed.validRows.length > 0 && (
              <div className="border border-slate-200 rounded-2xl overflow-hidden">
                <div className="overflow-x-auto max-h-56">
                  <table className="w-full text-left border-collapse text-xs sm:text-sm">
                    <thead className="bg-slate-50 text-slate-500 uppercase text-xs font-semibold border-b border-slate-200">
                      <tr>
                        <th className="py-2.5 px-3">Name</th>
                        <th className="py-2.5 px-3">Admission No</th>
                        <th className="py-2.5 px-3">Aadhar</th>
                        <th className="py-2.5 px-3">Class / Sec</th>
                        <th className="py-2.5 px-3">Roll No</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 text-slate-700">
                      {parsed.validRows.slice(0, 8).map((row, idx) => (
                        <tr key={`${row.admissionNo}-${idx}`}>
                          <td className="py-2 px-3 font-semibold text-slate-900">
                            {row.studentName}
                          </td>
                          <td className="py-2 px-3">{row.admissionNo}</td>
                          <td className="py-2 px-3 tabular-nums">{row.aadharNumber}</td>
                          <td className="py-2 px-3">
                            {row.className} - {row.section}
                          </td>
                          <td className="py-2 px-3">{row.rollNumber}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {parsed.validRows.length > 8 && (
                  <p className="text-xs text-slate-500 px-3 py-2 bg-slate-50 border-t border-slate-100">
                    Showing first 8 of {parsed.validRows.length} valid students
                  </p>
                )}
              </div>
            )}
          </div>
        )}

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 pt-2">
          <button
            type="button"
            disabled={isUploading}
            onClick={handleClose}
            className="px-6 py-2.5 rounded-full border border-slate-200 bg-white text-slate-700 text-sm font-bold hover:bg-slate-50 transition-colors cursor-pointer disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={isUploading || isParsing || !parsed || parsed.validRows.length === 0}
            onClick={() => void handleConfirmUpload()}
            className="px-6 py-2.5 rounded-full bg-[#6332ec] hover:bg-purple-800 text-white text-sm font-bold shadow-md shadow-purple-600/20 inline-flex items-center gap-2 transition-all cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Upload className="w-4 h-4" />
            <span>
              {isUploading
                ? "Uploading..."
                : `Upload ${parsed?.validRows.length ?? 0} Student${
                    parsed?.validRows.length === 1 ? "" : "s"
                  }`}
            </span>
          </button>
        </div>
      </div>
    </div>
  );
}
