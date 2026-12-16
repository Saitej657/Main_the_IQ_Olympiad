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

export interface AddStudentFormProps {
  onCancel: () => void;
  onSave: (newStudentData: StudentFormData) => void;
  initialData?: Partial<StudentFormData>;
  submitLabel?: string;
}

export interface SectionProps {
  formData: StudentFormData;
  handleChange: <K extends keyof StudentFormData>(
    field: K,
    value: StudentFormData[K]
  ) => void;
  onCancel?: () => void;
}
