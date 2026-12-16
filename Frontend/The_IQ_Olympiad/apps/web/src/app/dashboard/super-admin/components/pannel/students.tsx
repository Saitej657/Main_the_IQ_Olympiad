"use client";

import React, { useCallback, useEffect, useState } from "react";
import { StudentsHeader } from "./students/StudentsHeader";
import { StudentsStatCards } from "./students/StudentsStatCards";
import { StudentsFilterBar } from "./students/StudentsFilterBar";
import { StudentsTable } from "./students/StudentsTable";
import { StudentsPagination } from "./students/StudentsPagination";
import { AddStudentForm } from "./students/AddStudentForm";
import {
  createSuperAdminStudent,
  listSuperAdminSchools,
  listSuperAdminStudents,
  type SuperAdminSchool,
  type SuperAdminStudentRecord,
} from "@/lib/api/services/super-admin.service";

interface StudentsPanelProps {
  initialCard?: string | null;
}

export default function StudentsPanel({ initialCard = "total" }: StudentsPanelProps) {
  const [selectedCard, setSelectedCard] = useState<string | null>(initialCard);
  const [isAddingStudent, setIsAddingStudent] = useState<boolean>(false);
  const [activeStudents, setActiveStudents] = useState<SuperAdminStudentRecord[]>([]);
  const [inactiveStudents, setInactiveStudents] = useState<SuperAdminStudentRecord[]>([]);
  const [schools, setSchools] = useState<SuperAdminSchool[]>([]);

  useEffect(() => {
    if (initialCard !== undefined) {
      setSelectedCard(initialCard);
    }
  }, [initialCard]);

  const loadData = useCallback(async () => {
    try {
      const [studentsRes, schoolsRes] = await Promise.all([
        listSuperAdminStudents(),
        listSuperAdminSchools(),
      ]);
      setActiveStudents(studentsRes.active ?? []);
      setInactiveStudents(studentsRes.inactive ?? []);
      setSchools(schoolsRes ?? []);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleSelectCard = (id: string | null) => {
    setSelectedCard(id);
  };

  const handleClearCardFilter = () => {
    setSelectedCard(null);
  };

  const handleSaveStudent = async (newStudent: any) => {
    try {
      await createSuperAdminStudent({
        name: newStudent.name || newStudent.fullName || "Student",
        email: newStudent.email,
        phone: newStudent.phone,
        schoolName: newStudent.schoolName || newStudent.school,
        className: newStudent.className || newStudent.grade,
        rollNo: newStudent.rollNo,
        aadharNumber: newStudent.aadharNumber,
        hasDevice: newStudent.hasDevice,
        deviceTypes: newStudent.deviceTypes,
        regId: newStudent.regId,
        olympiad: newStudent.olympiad,
        status: "Active",
      });
      await loadData();
      setIsAddingStudent(false);
    } catch (err) {
      console.error("Failed to save student:", err);
    }
  };

  const totalCount = activeStudents.length + inactiveStudents.length;
  const displayedCount =
    selectedCard === "active"
      ? activeStudents.length
      : selectedCard === "inactive"
      ? inactiveStudents.length
      : selectedCard === "total"
      ? totalCount
      : schools.length;

  if (isAddingStudent) {
    return (
      <AddStudentForm
        onBack={() => setIsAddingStudent(false)}
        onSave={handleSaveStudent}
      />
    );
  }

  return (
    <div className="space-y-6 pb-8 font-sans">
      <StudentsHeader />
      <StudentsStatCards
        selectedCard={selectedCard}
        onSelectCard={handleSelectCard}
        totalCount={totalCount}
        activeCount={activeStudents.length}
        inactiveCount={inactiveStudents.length}
      />
      <StudentsFilterBar
        selectedCard={selectedCard}
        onSelectCard={handleSelectCard}
        onClearCardFilter={handleClearCardFilter}
        onAddStudentClick={() => setIsAddingStudent(true)}
      />
      <StudentsTable
        selectedCard={selectedCard}
        activeStudents={activeStudents}
        inactiveStudents={inactiveStudents}
        schools={schools}
      />
      <StudentsPagination
        selectedCard={selectedCard}
        totalCount={displayedCount}
      />
    </div>
  );
}
