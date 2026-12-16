"use client";

import { useCallback, useEffect, useState } from "react";
import { StudentRecord, ActiveCardType } from "./types";
import { initialTotalStudentsList, initialRegisteredStudentsList } from "./mockData";
import { StudentStatsCards } from "./StudentStatsCards";
import { StudentFilterBar } from "./StudentFilterBar";
import { StudentTable } from "./StudentTable";
import { AddStudentForm } from "./AddStudentForm";
import { DeleteStudentModal } from "./DeleteStudentModal";
import { BulkUploadStudentsModal } from "./BulkUploadStudentsModal";
import { ToastNotification, type ToastState } from "@/components/ToastNotification";
import { exportStudentsToExcel } from "@/lib/excel/studentExcel";
import { normalizeClassName } from "../add_student/options";
import { StudentFormData } from "../add_student/types";
import {
  bulkCreateSchoolAdminStudents,
  createSchoolAdminStudent,
  deleteSchoolAdminStudent,
  listSchoolAdminStudents,
  updateSchoolAdminStudent,
  type SchoolAdminStudentPayload,
} from "@/lib/api/services/school-admin.service";

function mapApiRowToStudentRecord(row: Record<string, unknown>): StudentRecord {
  const name = String(row.name ?? row.studentName ?? "");
  return {
    id: String(row.id ?? ""),
    name,
    gender: String(row.gender ?? ""),
    dob: String(row.dob ?? ""),
    admissionNo: String(row.admissionNo ?? ""),
    rollNumber: String(row.rollNumber ?? ""),
    bloodGroup: String(row.bloodGroup ?? ""),
    aadharNumber: String(row.aadharNumber ?? ""),
    className: normalizeClassName(row.className),
    section: String(row.section ?? ""),
    academicYear: String(row.academicYear ?? ""),
    phone: String(row.phone ?? ""),
    email: String(row.email ?? ""),
    guardianName: String(row.guardianName ?? ""),
    relationship: String(row.relationship ?? ""),
    guardianPhone: String(row.guardianPhone ?? ""),
    guardianEmail: String(row.guardianEmail ?? ""),
    address: String(row.address ?? ""),
    hasDevice: String(row.hasDevice ?? ""),
    deviceTypes: Array.isArray(row.deviceTypes)
      ? row.deviceTypes.map((d) => String(d)).filter(Boolean)
      : [],
    status: (row.status as StudentRecord["status"]) || "Active",
    avatarBg: String(row.avatarBg ?? "bg-[#E8F0FE] text-[#1A73E8]"),
    initials: String(row.initials ?? (name ? name.slice(0, 2).toUpperCase() : "ST")),
    avatarUrl: "",
    isRegistered: Boolean(row.isRegistered ?? true),
    score: typeof row.score === "number" ? row.score : null,
    totalMarks: typeof row.totalMarks === "number" ? row.totalMarks : null,
    percentage: typeof row.percentage === "number" ? row.percentage : null,
    scoreDisplay: String(row.scoreDisplay ?? "Not Attempted"),
  };
}

function toStudentPayload(formData: StudentFormData): SchoolAdminStudentPayload {
  return {
    studentName: formData.studentName.trim() || "New Student",
    gender: formData.gender,
    dob: formData.dob,
    admissionNo: formData.admissionNo,
    rollNumber: formData.rollNumber,
    bloodGroup: formData.bloodGroup,
    aadharNumber: formData.aadharNumber,
    phone: formData.phone,
    email: formData.email,
    className: formData.className,
    section: formData.section,
    academicYear: formData.academicYear,
    guardianName: formData.guardianName,
    relationship: formData.relationship,
    guardianPhone: formData.guardianPhone,
    guardianEmail: formData.guardianEmail,
    address: formData.address,
    hasDevice: formData.hasDevice,
    deviceTypes: formData.hasDevice === "No" ? [] : formData.deviceTypes,
    status: "Active",
    isRegistered: true,
  };
}

export function StudentsPanel() {
  const [isAddingStudent, setIsAddingStudent] = useState(false);
  const [editingStudent, setEditingStudent] = useState<StudentRecord | null>(null);
  const [deletingStudent, setDeletingStudent] = useState<StudentRecord | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [isBulkModalOpen, setIsBulkModalOpen] = useState(false);
  const [isBulkUploading, setIsBulkUploading] = useState(false);
  const [toast, setToast] = useState<ToastState | null>(null);

  const dismissToast = useCallback(() => setToast(null), []);
  const [activeCard, setActiveCard] = useState<ActiveCardType>("total");
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedClass, setSelectedClass] = useState("All Classes");
  const [selectedSection, setSelectedSection] = useState("All Sections");
  const [itemsPerPage, setItemsPerPage] = useState(10);
  const [currentPage, setCurrentPage] = useState(1);

  const [totalStudentsList, setTotalStudentsList] = useState<StudentRecord[]>(initialTotalStudentsList);
  const [registeredStudentsList, setRegisteredStudentsList] = useState<StudentRecord[]>(initialRegisteredStudentsList);

  useEffect(() => {
    const controller = new AbortController();
    listSchoolAdminStudents(controller.signal)
      .then((rows) => {
        const mapped = rows.map(mapApiRowToStudentRecord);
        setTotalStudentsList(mapped);
        setRegisteredStudentsList(mapped.filter((s) => s.isRegistered));
      })
      .catch(() => {
        // Keep empty state on failure
      });
    return () => controller.abort();
  }, []);

  const handleSaveStudent = async (formData: StudentFormData) => {
    try {
      const saved = await createSchoolAdminStudent(toStudentPayload(formData));
      const newStudent = mapApiRowToStudentRecord(saved);

      setTotalStudentsList((prev) => [newStudent, ...prev]);
      if (newStudent.isRegistered) {
        setRegisteredStudentsList((prev) => [newStudent, ...prev]);
      }
      setIsAddingStudent(false);
      setToast({ message: `Student "${newStudent.name}" added successfully.`, variant: "success" });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to save student";
      setToast({ message: msg, variant: "error" });
    }
  };

  const handleUpdateStudent = async (formData: StudentFormData) => {
    if (!editingStudent) return;
    try {
      const saved = await updateSchoolAdminStudent(
        editingStudent.id,
        toStudentPayload(formData)
      );
      const updated = mapApiRowToStudentRecord(saved);
      const replaceRow = (list: StudentRecord[]) =>
        list.map((item) => (item.id === editingStudent.id ? updated : item));

      setTotalStudentsList(replaceRow);
      setRegisteredStudentsList(replaceRow);
      setEditingStudent(null);
      setToast({ message: `Student "${updated.name}" updated successfully.`, variant: "success" });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to update student";
      setToast({ message: msg, variant: "error" });
    }
  };

  const handleConfirmDelete = async () => {
    if (!deletingStudent) return;
    setIsDeleting(true);
    const deletedName = deletingStudent.name;
    try {
      await deleteSchoolAdminStudent(deletingStudent.id);
      const removeRow = (list: StudentRecord[]) =>
        list.filter((item) => item.id !== deletingStudent.id);

      setTotalStudentsList(removeRow);
      setRegisteredStudentsList(removeRow);
      setDeletingStudent(null);
      setToast({ message: `Student "${deletedName}" deleted successfully.`, variant: "success" });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to delete student";
      setToast({ message: msg, variant: "error" });
    } finally {
      setIsDeleting(false);
    }
  };

  const handleBulkUpload = async (studentsPayload: SchoolAdminStudentPayload[]) => {
    setIsBulkUploading(true);
    try {
      const res = await bulkCreateSchoolAdminStudents(studentsPayload);
      const added = (res.students ?? []).map(mapApiRowToStudentRecord);
      if (added.length > 0) {
        setTotalStudentsList((prev) => [...added, ...prev]);
        setRegisteredStudentsList((prev) => [
          ...added.filter((s) => s.isRegistered),
          ...prev,
        ]);
      }
      setIsBulkModalOpen(false);
      setCurrentPage(1);

      if (res.insertedCount > 0) {
        const skipNote =
          res.skippedCount > 0 ? ` (${res.skippedCount} duplicate skipped)` : "";
        setToast({
          message: `Uploaded ${res.insertedCount} student${res.insertedCount === 1 ? "" : "s"} successfully${skipNote}.`,
          variant: "success",
        });
      } else {
        setToast({
          message: res.errors?.[0]?.reason || "No new students were imported.",
          variant: "error",
        });
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Bulk upload failed";
      setToast({ message: msg, variant: "error" });
    } finally {
      setIsBulkUploading(false);
    }
  };

  const query = searchTerm.trim().toLowerCase();
  const classQuery = normalizeClassName(selectedClass).toLowerCase();
  const sectionQuery = selectedSection.trim().toLowerCase();
  const isClassFilterActive =
    Boolean(classQuery) && selectedClass !== "All Classes";
  const isSectionFilterActive =
    Boolean(sectionQuery) && selectedSection !== "All Sections";

  const matchesFilters = (student: StudentRecord) => {
    const matchesSearch =
      !query ||
      student.name.toLowerCase().includes(query) ||
      student.admissionNo.toLowerCase().includes(query) ||
      student.rollNumber.toLowerCase().includes(query);

    const matchesClass =
      !isClassFilterActive ||
      student.className.trim().toLowerCase() === classQuery;
    const matchesSection =
      !isSectionFilterActive ||
      student.section.trim().toLowerCase() === sectionQuery;

    return matchesSearch && matchesClass && matchesSection;
  };

  const filteredAllStudents = totalStudentsList.filter(matchesFilters);
  const filteredRegisteredStudents = registeredStudentsList.filter(matchesFilters);
  const filteredStudents =
    activeCard === "registered" ? filteredRegisteredStudents : filteredAllStudents;

  const hasActiveFilters =
    Boolean(query) || isClassFilterActive || isSectionFilterActive;

  const activeClasses = Array.from(
    new Set(filteredStudents.map((s) => normalizeClassName(s.className)).filter(Boolean))
  ).sort((a, b) => {
    const numA = Number(a.replace(/^Class\s+/i, ""));
    const numB = Number(b.replace(/^Class\s+/i, ""));
    if (!Number.isNaN(numA) && !Number.isNaN(numB)) {
      return numA - numB;
    }
    return a.localeCompare(b);
  });

  const handleExportStudents = async () => {
    if (filteredStudents.length === 0) {
      setToast({ message: "No students available to export.", variant: "error" });
      return;
    }
    try {
      await exportStudentsToExcel(filteredStudents);
      setToast({
        message: `Exported ${filteredStudents.length} student${
          filteredStudents.length === 1 ? "" : "s"
        } to Excel.`,
        variant: "success",
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to export students";
      setToast({ message: msg, variant: "error" });
    }
  };

  let content: React.ReactNode;
  if (isAddingStudent) {
    content = (
      <AddStudentForm
        onCancel={() => setIsAddingStudent(false)}
        onSave={handleSaveStudent}
      />
    );
  } else if (editingStudent) {
    content = (
      <AddStudentForm
        key={editingStudent.id}
        initialData={{
          studentName: editingStudent.name,
          gender: editingStudent.gender || "Male",
          dob: editingStudent.dob || "",
          admissionNo: editingStudent.admissionNo,
          rollNumber: editingStudent.rollNumber,
          bloodGroup: editingStudent.bloodGroup || "",
          aadharNumber: editingStudent.aadharNumber || "",
          phone: editingStudent.phone,
          email: editingStudent.email,
          className: editingStudent.className,
          section: editingStudent.section,
          academicYear: editingStudent.academicYear || "",
          guardianName: editingStudent.guardianName || "",
          relationship: editingStudent.relationship || "",
          guardianPhone: editingStudent.guardianPhone || "",
          guardianEmail: editingStudent.guardianEmail || "",
          address: editingStudent.address || "",
          hasDevice: editingStudent.hasDevice || "",
          deviceTypes: editingStudent.deviceTypes ?? [],
        }}
        submitLabel="Update Student"
        onCancel={() => setEditingStudent(null)}
        onSave={handleUpdateStudent}
      />
    );
  } else {
    content = (
      <div className="space-y-6 w-full font-sans text-slate-900">
        <StudentStatsCards
          activeCard={activeCard}
          setActiveCard={(card) => {
            setActiveCard(card);
            setCurrentPage(1);
          }}
          totalCount={filteredAllStudents.length}
          registeredCount={filteredRegisteredStudents.length}
          classCount={activeClasses.length}
          classesList={activeClasses}
          isFiltered={hasActiveFilters}
        />

        <StudentFilterBar
          searchTerm={searchTerm}
          setSearchTerm={(term) => {
            setSearchTerm(term);
            setCurrentPage(1);
          }}
          selectedClass={selectedClass}
          setSelectedClass={(cls) => {
            setSelectedClass(cls);
            setCurrentPage(1);
          }}
          selectedSection={selectedSection}
          setSelectedSection={(sec) => {
            setSelectedSection(sec);
            setCurrentPage(1);
          }}
          onAddStudent={() => setIsAddingStudent(true)}
          onBulkUpload={() => setIsBulkModalOpen(true)}
          onExport={() => void handleExportStudents()}
        />

        <StudentTable
          students={filteredStudents}
          activeCard={activeCard}
          itemsPerPage={itemsPerPage}
          setItemsPerPage={setItemsPerPage}
          currentPage={currentPage}
          setCurrentPage={setCurrentPage}
          onEditStudent={(student) => setEditingStudent(student)}
          onDeleteStudent={(student) => setDeletingStudent(student)}
        />

        <DeleteStudentModal
          studentName={deletingStudent ? deletingStudent.name : null}
          isDeleting={isDeleting}
          onCancel={() => setDeletingStudent(null)}
          onConfirm={handleConfirmDelete}
        />

        <BulkUploadStudentsModal
          isOpen={isBulkModalOpen}
          isUploading={isBulkUploading}
          onClose={() => setIsBulkModalOpen(false)}
          onUpload={handleBulkUpload}
        />
      </div>
    );
  }

  return (
    <>
      {content}
      <ToastNotification toast={toast} onClose={dismissToast} />
    </>
  );
}

export default StudentsPanel;
