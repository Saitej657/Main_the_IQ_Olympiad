"use client";

import React, { useEffect, useState } from "react";
import { SchoolsHeader } from "./schools/SchoolsHeader";
import { SchoolsStatCards } from "./schools/SchoolsStatCards";
import { SchoolsFilterBar } from "./schools/SchoolsFilterBar";
import { SchoolsTable } from "./schools/SchoolsTable";
import { SchoolsPagination } from "./schools/SchoolsPagination";
import { AddSchoolForm } from "./schools/AddSchoolForm";
import type { SchoolRecord } from "./schools/mockData";
import {
  createSuperAdminSchool,
  listSuperAdminSchools,
} from "@/lib/api/services/super-admin.service";

export default function SchoolsPanel() {
  const [isAddingSchool, setIsAddingSchool] = useState<boolean>(false);
  const [schoolsList, setSchoolsList] = useState<SchoolRecord[]>([]);
  const [selectedFilter, setSelectedFilter] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");

  useEffect(() => {
    let active = true;
    listSuperAdminSchools()
      .then((data) => {
        if (active) setSchoolsList(data);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const handleSaveSchool = async (newSchool: any) => {
    try {
      const saved = await createSuperAdminSchool({
        name: newSchool.name,
        code: newSchool.code,
        branch: newSchool.branch,
        email: newSchool.email,
        phone: newSchool.phone,
        admin: newSchool.admin,
        location: newSchool.location,
        status: newSchool.status || "Active",
      });
      setSchoolsList((prev) => [
        saved,
        ...prev.map((s, i) => ({ ...s, num: i + 2 })),
      ]);
      setIsAddingSchool(false);
    } catch (err) {
      console.error("Failed to save school:", err);
    }
  };

  const filteredSchools = schoolsList.filter((school) => {
    const matchesFilter =
      selectedFilter === "all" ? true : school.status === selectedFilter;
    const q = searchQuery.toLowerCase().trim();
    const matchesSearch =
      !q ||
      school.name.toLowerCase().includes(q) ||
      school.code.toLowerCase().includes(q) ||
      school.admin.toLowerCase().includes(q) ||
      school.email.toLowerCase().includes(q) ||
      school.location.toLowerCase().includes(q);

    return matchesFilter && matchesSearch;
  });

  if (isAddingSchool) {
    return (
      <AddSchoolForm
        onBack={() => setIsAddingSchool(false)}
        onSave={handleSaveSchool}
      />
    );
  }

  return (
    <div className="space-y-6 pb-8 font-sans">
      <SchoolsHeader onAddSchoolClick={() => setIsAddingSchool(true)} />
      <SchoolsStatCards
        selectedFilter={selectedFilter}
        onSelectFilter={(id) => setSelectedFilter(id)}
        schools={schoolsList}
      />
      <SchoolsFilterBar
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        selectedFilter={selectedFilter}
        onClearFilter={() => {
          setSelectedFilter("all");
          setSearchQuery("");
        }}
      />
      <SchoolsTable schools={filteredSchools} />
      <SchoolsPagination
        count={filteredSchools.length}
        total={schoolsList.length}
        filterLabel={selectedFilter}
      />
    </div>
  );
}
