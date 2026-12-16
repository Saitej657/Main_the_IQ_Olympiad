export interface StudentRecord {
  id: string;
  name: string;
  gender?: string;
  dob?: string;
  admissionNo: string;
  rollNumber: string;
  bloodGroup?: string;
  aadharNumber?: string;
  className: string;
  section: string;
  academicYear?: string;
  phone: string;
  email: string;
  guardianName?: string;
  relationship?: string;
  guardianPhone?: string;
  guardianEmail?: string;
  address?: string;
  hasDevice?: string;
  deviceTypes?: string[];
  status: "Active" | "Inactive" | "Pending";
  avatarBg: string;
  initials: string;
  avatarUrl: string;
  isRegistered: boolean;
  score?: number | null;
  totalMarks?: number | null;
  percentage?: number | null;
  scoreDisplay?: string;
}

export type ActiveCardType = "total" | "registered";

export interface StudentFormData {
  studentName: string;
  gender: string;
  dob: string;
  admissionNo: string;
  rollNumber: string;
  bloodGroup: string;
  aadharNumber: string;
  phone: string;
  email: string;
  className: string;
  section: string;
  academicYear: string;
  guardianName: string;
  relationship: string;
  guardianPhone: string;
  guardianEmail: string;
  address: string;
  hasDevice: string;
  deviceTypes: string[];
  photoUrl?: string;
}
