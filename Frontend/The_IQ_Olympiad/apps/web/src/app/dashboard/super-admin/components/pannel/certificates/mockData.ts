import { CertificateRecord, CertificatesStatCardData } from "./types";

export const initialCertificatesData: CertificateRecord[] = [];

export const participationCertificatesData: CertificateRecord[] = [];

export const pendingCertificatesData: CertificateRecord[] = [];

export const totalCertificatesData: CertificateRecord[] = [];

export const certificatesStatCardsData: CertificatesStatCardData[] = [
  { id: "merit", title: "Merit Certificates Issued", value: "0", subtitle: "Issued to top performers", iconBg: "bg-purple-100/80", iconColor: "text-purple-600" },
  { id: "participation", title: "Participation Certificates Issued", value: "0", subtitle: "Issued to participants", iconBg: "bg-emerald-100/80", iconColor: "text-emerald-600" },
  { id: "pending", title: "Pending Certificates", value: "0", subtitle: "Yet to be issued", iconBg: "bg-amber-100/80", iconColor: "text-amber-600" },
  { id: "total", title: "Total Certificates Issued", value: "0", subtitle: "Across all types", iconBg: "bg-blue-100/80", iconColor: "text-blue-600" },
];
