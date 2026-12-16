"use client";

import { Download, Search, Plus, Upload } from "lucide-react";
import { CustomSelectField } from "@/components/CustomSelectField";
import { CLASS_OPTIONS, SECTION_OPTIONS } from "../add_student/options";

const FILTER_SELECT_CLASS =
  "appearance-none bg-slate-50 border border-slate-200 text-sm sm:text-base font-medium text-slate-700 py-3 pl-4 pr-10 rounded-full cursor-pointer hover:border-purple-300 focus:outline-none shadow-2xs";
const FILTER_INPUT_CLASS =
  "w-44 bg-white border border-slate-200 rounded-full px-4 py-2 text-sm font-medium text-slate-800 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-purple-500/20 focus:border-purple-400";
const FILTER_CHEVRON_CLASS =
  "w-4 h-4 text-slate-500 absolute right-3.5 top-1/2 -translate-y-1/2 pointer-events-none stroke-[2]";

interface StudentFilterBarProps {
  searchTerm: string;
  setSearchTerm: (val: string) => void;
  selectedClass: string;
  setSelectedClass: (val: string) => void;
  selectedSection: string;
  setSelectedSection: (val: string) => void;
  onAddStudent: () => void;
  onBulkUpload: () => void;
  onExport: () => void;
}

export function StudentFilterBar({
  searchTerm,
  setSearchTerm,
  selectedClass,
  setSelectedClass,
  selectedSection,
  setSelectedSection,
  onAddStudent,
  onBulkUpload,
  onExport,
}: StudentFilterBarProps) {
  return (
    <div className="bg-white rounded-3xl p-4 sm:p-5 border border-slate-200/80 shadow-sm flex flex-col md:flex-row items-start justify-between gap-4">
      {/* Search Input Bar with Clean Font Weight */}
      <div className="relative w-full md:w-96">
        <Search className="w-5 h-5 text-slate-400 absolute left-4 top-1/2 -translate-y-1/2 stroke-[2]" />
        <input
          type="text"
          placeholder="Search by name, roll number or admission no."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="w-full bg-slate-50 border border-slate-200 text-sm sm:text-base font-normal text-slate-800 placeholder:text-slate-400 pl-11 pr-4 py-3 rounded-full focus:outline-none focus:ring-2 focus:ring-purple-500/20 focus:bg-white transition-all shadow-2xs"
        />
      </div>

      {/* Right Dropdowns & Add Student Button with Clean Font Weight */}
      <div className="flex flex-wrap items-start gap-3.5 w-full md:w-auto justify-end">
        {/* Class Filter */}
        <CustomSelectField
          value={selectedClass}
          onChange={setSelectedClass}
          options={[...CLASS_OPTIONS]}
          placeholder="All Classes"
          emptyOptionValue="All Classes"
          customPlaceholder="Enter custom class"
          selectClassName={FILTER_SELECT_CLASS}
          inputClassName={FILTER_INPUT_CLASS}
          chevronClassName={FILTER_CHEVRON_CLASS}
        />

        {/* Section Filter */}
        <CustomSelectField
          value={selectedSection}
          onChange={setSelectedSection}
          options={[...SECTION_OPTIONS]}
          placeholder="All Sections"
          emptyOptionValue="All Sections"
          customPlaceholder="Enter custom section"
          selectClassName={FILTER_SELECT_CLASS}
          inputClassName={FILTER_INPUT_CLASS}
          chevronClassName={FILTER_CHEVRON_CLASS}
        />

        {/* Export Button */}
        <button
          type="button"
          onClick={onExport}
          className="inline-flex items-center space-x-2 bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 font-semibold text-sm sm:text-base px-5 py-3 rounded-full shadow-2xs transition-all cursor-pointer"
        >
          <Download className="w-4 h-4 stroke-[2.2]" />
          <span>Export</span>
        </button>

        {/* Bulk Upload Button */}
        <button
          type="button"
          onClick={onBulkUpload}
          className="inline-flex items-center space-x-2 bg-white hover:bg-purple-50 text-[#6332ec] border border-purple-200 font-semibold text-sm sm:text-base px-5 py-3 rounded-full shadow-2xs transition-all cursor-pointer"
        >
          <Upload className="w-4 h-4 stroke-[2.2]" />
          <span>Bulk Upload</span>
        </button>

        {/* Add Student Button */}
        <button
          type="button"
          onClick={onAddStudent}
          className="inline-flex items-center space-x-2 bg-[#6332ec] hover:bg-purple-800 text-white font-semibold text-sm sm:text-base px-6 py-3 rounded-full shadow-md shadow-purple-600/20 transition-all cursor-pointer"
        >
          <Plus className="w-5 h-5 stroke-[2]" />
          <span>Add Student</span>
        </button>
      </div>
    </div>
  );
}
