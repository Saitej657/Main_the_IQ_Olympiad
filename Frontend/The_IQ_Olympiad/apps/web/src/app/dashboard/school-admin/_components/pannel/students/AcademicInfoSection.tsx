"use client";

import { CustomSelectField } from "@/components/CustomSelectField";
import { getAcademicYearOptions } from "@/lib/academicYear";
import { CLASS_OPTIONS, SECTION_OPTIONS } from "../add_student/options";
import { StudentFormData } from "./types";

const SELECT_CLASS =
  "w-full bg-white border border-slate-200 rounded-xl px-4 py-2.5 text-body text-slate-800 appearance-none focus:outline-none focus:ring-2 focus:ring-purple-500/20 focus:border-purple-500 transition-all cursor-pointer";
const INPUT_CLASS =
  "w-full bg-white border border-slate-200 rounded-xl px-4 py-2.5 text-body text-slate-800 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-purple-500/20 focus:border-purple-500 transition-all";

interface AcademicInfoProps {
  formData: StudentFormData;
  handleChange: (field: keyof StudentFormData, value: string) => void;
}

export function AcademicInfoSection({ formData, handleChange }: AcademicInfoProps) {
  return (
    <div className="bg-white rounded-3xl p-6 sm:p-8 border border-slate-200/80 shadow-xs space-y-6">
      <h2 className="text-h2 font-bold text-[#1E1B4B]">Academic Information</h2>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
        {/* Class */}
        <div>
          <label className="block text-label font-bold text-slate-800 mb-2">
            Class <span className="text-purple-600">*</span>
          </label>
          <CustomSelectField
            value={formData.className}
            onChange={(val) => handleChange("className", val)}
            options={[...CLASS_OPTIONS]}
            placeholder="Select class"
            customPlaceholder="Enter custom class"
            selectClassName={SELECT_CLASS}
            inputClassName={INPUT_CLASS}
            required
          />
        </div>

        {/* Section */}
        <div>
          <label className="block text-label font-bold text-slate-800 mb-2">
            Section <span className="text-purple-600">*</span>
          </label>
          <CustomSelectField
            value={formData.section}
            onChange={(val) => handleChange("section", val)}
            options={[...SECTION_OPTIONS]}
            placeholder="Select section"
            customPlaceholder="Enter custom section"
            selectClassName={SELECT_CLASS}
            inputClassName={INPUT_CLASS}
            required
          />
        </div>

        {/* Academic Year */}
        <div>
          <label className="block text-label font-bold text-slate-800 mb-2">
            Academic Year <span className="text-purple-600">*</span>
          </label>
          <CustomSelectField
            value={formData.academicYear}
            onChange={(val) => handleChange("academicYear", val)}
            options={getAcademicYearOptions()}
            placeholder="Select academic year"
            customPlaceholder="Enter custom academic year (e.g. 2026-27)"
            selectClassName={SELECT_CLASS}
            inputClassName={INPUT_CLASS}
            required
          />
        </div>

        {/* Roll Number */}
        <div>
          <label className="block text-label font-bold text-slate-800 mb-2">
            Roll Number <span className="text-purple-600">*</span>
          </label>
          <input
            type="text"
            placeholder="Enter roll number"
            value={formData.rollNumber}
            onChange={(e) => handleChange("rollNumber", e.target.value)}
            className="w-full bg-white border border-slate-200 rounded-xl px-4 py-2.5 text-body text-slate-800 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-purple-500/20 focus:border-purple-500 transition-all"
            required
          />
        </div>
      </div>
    </div>
  );
}
