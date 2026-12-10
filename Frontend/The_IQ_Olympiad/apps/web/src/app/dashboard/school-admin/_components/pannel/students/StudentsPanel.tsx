"use client";

import { useEffect, useState } from "react";
import { StudentRecord, ActiveCardType } from "./types";
import { initialTotalStudentsList, initialRegisteredStudentsList } from "./mockData";
import { StudentStatsCards } from "./StudentStatsCards";
import { StudentFilterBar } from "./StudentFilterBar";
import { StudentTable } from "./StudentTable";
import { AddStudentForm } from "./AddStudentForm";
import { StudentFormData } from "../add_student/types";
import {
  createSchoolAdminStudent,
  listSchoolAdminStudents,
} from "@/lib/api/services/school-admin.service";

export function StudentsPanel() {
  const [isAddingStudent, setIsAddingStudent] = useState(false);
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
        const mapped: StudentRecord[] = rows.map((row) => ({
          id: String(row.id ?? ""),
          name: String(row.name ?? row.studentName ?? ""),
          admissionNo: String(row.admissionNo ?? ""),
          rollNumber: String(row.rollNumber ?? ""),
          className: String(row.className ?? ""),
          section: String(row.section ?? ""),
          phone: String(row.phone ?? ""),
          email: String(row.email ?? ""),
          status: (row.status as StudentRecord["status"]) || "Active",
          avatarBg: String(row.avatarBg ?? "bg-[#E8F0FE] text-[#1A73E8]"),
          initials: String(row.initials ?? "ST"),
          avatarUrl: "",
          isRegistered: Boolean(row.isRegistered ?? true),
          score: typeof row.score === "number" ? row.score : null,
          totalMarks: typeof row.totalMarks === "number" ? row.totalMarks : null,
          percentage: typeof row.percentage === "number" ? row.percentage : null,
          scoreDisplay: String(row.scoreDisplay ?? "Not Attempted"),
        }));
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
      const saved = await createSchoolAdminStudent({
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
        previousSchool: formData.previousSchool,
        transportRequired: formData.transportRequired,
        medicalCondition: formData.medicalCondition,
        status: "Active",
        isRegistered: true,
      });

      const newStudent: StudentRecord = {
        id: String(saved.id ?? Date.now().toString()),
        name: String(saved.name ?? formData.studentName),
        admissionNo: String(saved.admissionNo ?? formData.admissionNo),
        rollNumber: String(saved.rollNumber ?? formData.rollNumber),
        className: String(saved.className ?? formData.className),
        section: String(saved.section ?? formData.section),
        phone: String(saved.phone ?? formData.phone),
        email: String(saved.email ?? formData.email),
        status: "Active",
        avatarBg: String(saved.avatarBg ?? "bg-[#E8F0FE] text-[#1A73E8]"),
        initials: String(
          saved.initials ??
            (formData.studentName ? formData.studentName.slice(0, 2).toUpperCase() : "ST")
        ),
        avatarUrl: "",
        isRegistered: Boolean(saved.isRegistered ?? true),
      };

      setTotalStudentsList((prev) => [newStudent, ...prev]);
      if (newStudent.isRegistered) {
        setRegisteredStudentsList((prev) => [newStudent, ...prev]);
      }
      setIsAddingStudent(false);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to save student";
      alert(msg);
    }
  };

  if (isAddingStudent) {
    return (
      <AddStudentForm
        onCancel={() => setIsAddingStudent(false)}
        onSave={handleSaveStudent}
      />
    );
  }

  const currentDataset = activeCard === "registered" ? registeredStudentsList : totalStudentsList;

  const filteredStudents = currentDataset.filter((student) => {
    const matchesSearch =
      student.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      student.admissionNo.toLowerCase().includes(searchTerm.toLowerCase()) ||
      student.rollNumber.includes(searchTerm);

    const matchesClass = selectedClass === "All Classes" || student.className === selectedClass;
    const matchesSection = selectedSection === "All Sections" || student.section === selectedSection;

    return matchesSearch && matchesClass && matchesSection;
  });

  return (
    <div className="space-y-6 w-full font-sans text-slate-900">
      <StudentStatsCards
        activeCard={activeCard}
        setActiveCard={setActiveCard}
        totalCount={totalStudentsList.length}
        registeredCount={registeredStudentsList.length}
      />

      <StudentFilterBar
        searchTerm={searchTerm}
        setSearchTerm={setSearchTerm}
        selectedClass={selectedClass}
        setSelectedClass={setSelectedClass}
        selectedSection={selectedSection}
        setSelectedSection={setSelectedSection}
        onAddStudent={() => setIsAddingStudent(true)}
      />

      <StudentTable
        students={filteredStudents}
        activeCard={activeCard}
        itemsPerPage={itemsPerPage}
        setItemsPerPage={setItemsPerPage}
        currentPage={currentPage}
        setCurrentPage={setCurrentPage}
      />
    </div>
  );
}

export default StudentsPanel;
