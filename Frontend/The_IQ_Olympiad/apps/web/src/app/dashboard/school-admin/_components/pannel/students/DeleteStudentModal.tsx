"use client";

import React, { useEffect } from "react";
import { Trash2 } from "lucide-react";

interface DeleteStudentModalProps {
  studentName: string | null;
  isDeleting?: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}

export function DeleteStudentModal({
  studentName,
  isDeleting = false,
  onCancel,
  onConfirm,
}: DeleteStudentModalProps) {
  const isOpen = studentName !== null;

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && isOpen && !isDeleting) {
        onCancel();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, isDeleting, onCancel]);

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4 animate-in fade-in duration-200"
      onClick={() => {
        if (!isDeleting) onCancel();
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="bg-white rounded-3xl p-8 sm:p-9 max-w-md w-full shadow-2xl flex flex-col items-center text-center animate-in zoom-in-95 duration-200 border border-slate-100"
      >
        <div className="w-16 h-16 rounded-full bg-red-50 border-8 border-red-50/60 text-red-500 flex items-center justify-center mb-5 shrink-0 shadow-inner">
          <Trash2 className="w-7 h-7 stroke-[2.2]" />
        </div>

        <h3 className="text-xl font-bold text-slate-900 tracking-tight">
          Delete Student
        </h3>

        <p className="text-sm text-slate-500 font-medium mt-2 leading-relaxed max-w-xs">
          Are you sure you want to delete{" "}
          <span className="font-semibold text-slate-800">{studentName}</span>?
        </p>

        <div className="grid grid-cols-2 gap-3.5 w-full mt-7">
          <button
            type="button"
            disabled={isDeleting}
            onClick={onCancel}
            className="w-full py-3 px-4 rounded-xl border border-slate-200 bg-white text-slate-700 font-bold hover:bg-slate-50 active:scale-[0.98] transition-all cursor-pointer shadow-xs disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={isDeleting}
            onClick={onConfirm}
            className="w-full py-3 px-4 rounded-xl bg-[#DC2626] text-white font-bold hover:bg-red-700 active:scale-[0.98] transition-all cursor-pointer shadow-md shadow-red-500/20 disabled:opacity-50"
          >
            {isDeleting ? "Deleting..." : "Confirm"}
          </button>
        </div>
      </div>
    </div>
  );
}
