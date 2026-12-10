"use client";

import React, { useState, useSyncExternalStore } from "react";
import { ApiError, patchStudentProfile, type StudentClass } from "@/lib/api";
import { getAccessToken } from "@/lib/auth/token-storage";
import { StudentPanelChrome } from "../Common/StudentPanelChrome";
import { Sidebar } from "../Common/Sidebar";
import { HeaderBar } from "../Common/HeaderBar";
import { useStudentMe } from "../../StudentMeProvider";
import { getStudentDisplayName } from "../../lib/displayName";
import type { StudentProfile } from "../../types";
import {
  PersonalInformationCard,
  AcademicInformationCard,
  IdentityInformationCard,
  SecurityCard,
  ActivitySummaryCard,
  PrivacyBanner,
  ChangePasswordModal,
  CompleteProfileCard,
  type StudentProfileData,
} from "./Profile/index";

interface PanelProps {
  activeTab?: string;
  onSelectTab?: (tabId: string, subtabId?: string) => void;
}

function subscribeToStudentProfileStore(onStoreChange: () => void) {
  if (typeof window === "undefined") {
    return () => {};
  }
  window.addEventListener("storage", onStoreChange);
  window.addEventListener("student_profile_updated", onStoreChange);
  return () => {
    window.removeEventListener("storage", onStoreChange);
    window.removeEventListener("student_profile_updated", onStoreChange);
  };
}

function getStudentProfileStoreSnapshot(): string {
  if (typeof window === "undefined") {
    return "|";
  }
  const fullName = localStorage.getItem("student_custom_name") ?? "";
  const avatarUrl = localStorage.getItem("student_custom_avatar") ?? "";
  return `${fullName}|${avatarUrl}`;
}

function getStudentProfileServerSnapshot(): string {
  return "|";
}

function parseStoredProfileSnapshot(
  snapshot: string
): Pick<StudentProfileData, "fullName" | "avatarUrl"> {
  const separatorIndex = snapshot.indexOf("|");
  const fullName = separatorIndex >= 0 ? snapshot.slice(0, separatorIndex) : "";
  const avatarUrl = separatorIndex >= 0 ? snapshot.slice(separatorIndex + 1) : "";
  return {
    fullName,
    ...(avatarUrl ? { avatarUrl } : {}),
  };
}

function ProfilePanelBody({
  activeTab,
  onSelectTab,
  student,
}: {
  activeTab: string;
  onSelectTab?: (tabId: string, subtabId?: string) => void;
  student: StudentProfile;
}) {
  const { profileForm, refetch } = useStudentMe();
  const storedSnapshot = useSyncExternalStore(
    subscribeToStudentProfileStore,
    getStudentProfileStoreSnapshot,
    getStudentProfileServerSnapshot
  );
  const storedProfile = parseStoredProfileSnapshot(storedSnapshot);
  const [overrides, setOverrides] = useState<Partial<StudentProfileData>>({});
  const [isEditingProfile, setIsEditingProfile] = useState(false);
  const [isSavingProfile, setIsSavingProfile] = useState(false);
  const [isPasswordModalOpen, setIsPasswordModalOpen] = useState(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const fallbackProfile: StudentProfileData = {
    fullName: getStudentDisplayName(student.name),
    className: student.grade || "Class 10",
    email: "student@example.com",
    phone: "+91",
    schoolName: student.school || "School",
    academicYear: "2026-27",
    section: "A",
    rollNumber: "Not assigned",
    studentId: "IQO-STU-001",
    dateOfBirth: "Not provided",
    gender: "Not specified",
    country: "India",
    aadharNumber: "",
    isAadharVerified: false,
  };

  const profileData: StudentProfileData = {
    ...(profileForm || fallbackProfile),
    ...overrides,
  };

  const mergedProfile: StudentProfileData = {
    ...profileData,
    // The API is the source of truth for the name. A name cached in
    // localStorage could belong to a previous user on a shared computer.
    fullName: profileData.fullName,
    ...(profileData.avatarUrl || storedProfile.avatarUrl
      ? { avatarUrl: profileData.avatarUrl || storedProfile.avatarUrl }
      : {}),
  };

  const handleFieldChange = (field: keyof StudentProfileData, value: string) => {
    setOverrides((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  const handleSaveField = (fieldLabel?: string) => {
    setToastMessage(fieldLabel || "Saved successfully!");
    setTimeout(() => setToastMessage(null), 3000);
  };

  const toStudentClassEnum = (value?: string): StudentClass | undefined => {
    if (!value) return undefined;
    const match = value.match(/(\d+)/);
    if (!match) return undefined;
    const key = `CLASS_${match[1]}` as StudentClass;
    const valid: StudentClass[] = [
      "CLASS_7",
      "CLASS_8",
      "CLASS_9",
      "CLASS_10",
      "CLASS_11",
      "CLASS_12",
    ];
    return valid.includes(key) ? key : undefined;
  };

  const handleSaveAllProfileFields = async () => {
    const token = getAccessToken();
    if (!token) {
      handleSaveField("Please sign in again to save your profile.");
      return;
    }

    setIsSavingProfile(true);
    try {
      const academicClass = toStudentClassEnum(mergedProfile.className);
      const cleanSection = (mergedProfile.section || "")
        .replace(/^Section\s+/i, "")
        .trim()
        .toUpperCase();
      const cleanAadhar = (overrides.aadharNumber ?? "").replace(/\D/g, "");
      if (cleanAadhar && cleanAadhar.length !== 12) {
        handleSaveField("Aadhar number must be exactly 12 digits.");
        setIsSavingProfile(false);
        return;
      }

      await patchStudentProfile(token, {
        ...(mergedProfile.fullName?.trim() ? { fullName: mergedProfile.fullName.trim() } : {}),
        ...(academicClass ? { academicClass } : {}),
        ...(cleanSection ? { section: cleanSection } : {}),
        ...(mergedProfile.rollNumber && mergedProfile.rollNumber !== "Not assigned"
          ? { rollNumber: mergedProfile.rollNumber.trim() }
          : {}),
        ...(mergedProfile.academicYear && /^\d{4}-\d{2}$/.test(mergedProfile.academicYear.trim())
          ? { academicYear: mergedProfile.academicYear.trim() }
          : {}),
        ...(mergedProfile.dateOfBirth &&
        /^\d{4}-\d{2}-\d{2}$/.test(mergedProfile.dateOfBirth.trim())
          ? { dateOfBirth: mergedProfile.dateOfBirth.trim() }
          : {}),
        ...(cleanAadhar.length === 12 ? { aadharNumber: cleanAadhar } : {}),
      });

      setOverrides({});
      setIsEditingProfile(false);
      refetch();
      handleSaveField("Profile information updated successfully!");
    } catch (err) {
      const message =
        err instanceof ApiError
          ? err.message
          : "Unable to save profile changes. Please try again.";
      handleSaveField(message);
    } finally {
      setIsSavingProfile(false);
    }
  };

  const handleChangeEmail = () => {
    setToastMessage(
      "Please contact the school admin to update your registered email address."
    );
    setTimeout(() => setToastMessage(null), 3500);
  };

  return (
    <div className="flex h-screen overflow-hidden bg-[#F8FAFC] font-sans antialiased text-slate-900">
      <Sidebar student={student} activeTab={activeTab} onSelectTab={onSelectTab} />

      <div className="flex-1 flex flex-col h-screen overflow-y-auto min-w-0">
        <HeaderBar student={student} onSelectTab={onSelectTab} />

        <main className="flex-1 p-4 md:p-6 space-y-4 sm:space-y-5">
          {toastMessage && (
            <div className="fixed bottom-6 right-6 z-50 bg-slate-900 text-white px-4 py-2.5 rounded-xl shadow-xl border border-slate-700 text-xs sm:text-sm font-bold flex items-center gap-2.5 animate-fade-in">
              <span className="text-emerald-400 text-base">✓</span>
              <span>{toastMessage}</span>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="text-xl sm:text-2xl font-black text-slate-900 tracking-tight leading-tight">
                Profile Information
              </h1>
              <p className="text-xs font-medium text-slate-500 mt-0.5">
                View and manage your personal, academic, and identity information.
              </p>
            </div>
            <div className="flex items-center gap-2">
              {isEditingProfile ? (
                <>
                  <button
                    type="button"
                    disabled={isSavingProfile}
                    onClick={() => {
                      setOverrides({});
                      setIsEditingProfile(false);
                    }}
                    className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50 disabled:opacity-60 cursor-pointer transition"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    disabled={isSavingProfile}
                    onClick={() => void handleSaveAllProfileFields()}
                    className="rounded-xl bg-violet-600 px-4 py-2 text-xs font-extrabold text-white hover:bg-violet-700 disabled:opacity-60 cursor-pointer shadow-sm transition"
                  >
                    {isSavingProfile ? "Saving…" : "Save Changes"}
                  </button>
                </>
              ) : (
                <button
                  type="button"
                  onClick={() => setIsEditingProfile(true)}
                  className="rounded-xl bg-violet-600 px-4 py-2 text-xs font-extrabold text-white hover:bg-violet-700 cursor-pointer shadow-sm transition"
                >
                  Edit Profile
                </button>
              )}
            </div>
          </div>

          <CompleteProfileCard />

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-5 items-stretch">
            <PersonalInformationCard
              profile={mergedProfile}
              isEditing={isEditingProfile}
              onChange={handleFieldChange}
              onSave={handleSaveField}
              onPhotoUploaded={refetch}
            />

            <AcademicInformationCard
              profile={mergedProfile}
              isEditing={isEditingProfile}
              onChange={handleFieldChange}
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 sm:gap-5 items-stretch">
            <IdentityInformationCard
              profile={mergedProfile}
              isEditing={isEditingProfile}
              onChange={handleFieldChange}
            />

            <SecurityCard
              email={mergedProfile.email}
              onChangePassword={() => setIsPasswordModalOpen(true)}
              onChangeEmail={handleChangeEmail}
            />

            <ActivitySummaryCard
              onViewDetailedAnalytics={() => onSelectTab?.("results")}
            />
          </div>

          <PrivacyBanner />
        </main>
      </div>

      <ChangePasswordModal
        isOpen={isPasswordModalOpen}
        onClose={() => setIsPasswordModalOpen(false)}
        phone={mergedProfile.phone}
      />
    </div>
  );
}

export default function StudentProfilePanel({
  activeTab = "profile",
  onSelectTab,
}: PanelProps) {
  return (
    <StudentPanelChrome activeTab={activeTab} onSelectTab={onSelectTab}>
      {({ student, activeTab, onSelectTab }) => (
        <ProfilePanelBody
          student={student}
          activeTab={activeTab}
          onSelectTab={onSelectTab}
        />
      )}
    </StudentPanelChrome>
  );
}
