"use client";

import React, { useState } from "react";
import { ExamRecord } from "../exams/types";
import { BasicInformationSection } from "./BasicInformationSection";
import { ClassesSelectionSection } from "./ClassesSelectionSection";
import { AdditionalInformationSection } from "./AdditionalInformationSection";
import type { SchoolAdminExamPayload } from "@/lib/api/services/school-admin.service";

interface AddExamFormProps {
  onCancel: () => void;
  onSave: (newExam: ExamRecord, fullPayload?: SchoolAdminExamPayload) => void;
}

export function AddExamForm({ onCancel, onSave }: AddExamFormProps) {
  const [formData, setFormData] = useState({
    examName: "",
    examCode: "",
    subject: "",
    examDate: "",
    duration: "",
    startTime: "",
    endTime: "",
    regStartDate: "",
    regEndDate: "",
    maxParticipants: "",
    examFee: "",
    lateFee: "",
    instructions: "",
    examPattern: "",
  });

  const [classSelectionType, setClassSelectionType] = useState<"all" | "custom">("custom");
  const [selectedClasses, setSelectedClasses] = useState<string[]>([]);

  const handleChange = (field: string, value: string) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  const toggleSelectClass = (cls: string) => {
    if (selectedClasses.includes(cls)) {
      setSelectedClasses(selectedClasses.filter((c) => c !== cls));
    } else {
      setSelectedClasses([...selectedClasses, cls]);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.examName.trim() || !formData.examCode.trim()) return;

    const formattedClasses =
      classSelectionType === "all"
        ? "All Classes"
        : selectedClasses.length > 0
        ? selectedClasses.join(", ")
        : "";

    const schedule =
      formData.startTime && formData.endTime
        ? `${formData.startTime} - ${formData.endTime}`
        : "";

    const fullPayload: SchoolAdminExamPayload = {
      examName: formData.examName.trim(),
      examCode: formData.examCode.trim().toUpperCase(),
      subject: formData.subject,
      classes: formattedClasses,
      classSelectionType,
      selectedClasses,
      examDate: formData.examDate,
      duration: formData.duration,
      startTime: formData.startTime,
      endTime: formData.endTime,
      schedule,
      regStartDate: formData.regStartDate,
      regEndDate: formData.regEndDate,
      registrationEnds: formData.regEndDate,
      maxParticipants: formData.maxParticipants,
      examFee: formData.examFee,
      lateFee: formData.lateFee,
      instructions: formData.instructions,
      examPattern: formData.examPattern,
      status: "Open",
    };

    onSave(
      {
        id: `exam-${Date.now()}`,
        examName: fullPayload.examName,
        examCode: fullPayload.examCode,
        classes: formattedClasses || "-",
        examDate: formData.examDate || "-",
        schedule: schedule || "-",
        duration: formData.duration || "-",
        registrationEnds: formData.regEndDate || "-",
        daysLeft: "Open",
        status: "Open",
      },
      fullPayload
    );
  };

  return (
    <div className="w-full font-sans text-slate-900 pb-12 animate-in fade-in duration-300">
      <form onSubmit={handleSubmit} className="space-y-6 w-full">
        {/* 3 Main Sections */}
        <BasicInformationSection formData={formData} handleChange={handleChange} />
        <ClassesSelectionSection
          classSelectionType={classSelectionType}
          setClassSelectionType={setClassSelectionType}
          selectedClasses={selectedClasses}
          toggleSelectClass={toggleSelectClass}
        />
        <AdditionalInformationSection formData={formData} handleChange={handleChange} />

        {/* Bottom Action Bar */}
        <div className="flex items-center justify-between pt-4">
          <button
            type="button"
            onClick={onCancel}
            className="px-8 py-3 bg-white border border-slate-200 hover:bg-slate-50 text-slate-700 font-extrabold text-sm rounded-full transition-colors cursor-pointer shadow-2xs"
          >
            Cancel
          </button>
          <button
            type="submit"
            className="px-8 py-3 bg-[#6332ec] hover:bg-purple-800 text-white font-black text-sm rounded-full shadow-md shadow-purple-600/20 transition-all cursor-pointer"
          >
            Save Exam
          </button>
        </div>
      </form>
    </div>
  );
}

export default AddExamForm;
