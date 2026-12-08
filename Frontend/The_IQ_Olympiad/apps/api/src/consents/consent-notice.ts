/**
 * Versioned privacy notice shown to a parent/guardian before they consent.
 *
 * IMPORTANT: this text is a working draft. Have counsel review it against the
 * DPDP Act, 2023 / DPDP Rules before launch. Bump `version` on ANY material
 * change: existing consents then stop counting and guardians are asked again.
 */
export const CONSENT_NOTICE_VERSION = '2026-12-v1';

export type ConsentNotice = {
  version: string;
  controller: string;
  purposes: string[];
  dataCollected: string[];
  commitments: string[];
  rights: string[];
  contactEmail: string | null;
};

export function getConsentNotice(): ConsentNotice {
  return {
    version: CONSENT_NOTICE_VERSION,
    controller: 'The IQ Olympiad',
    purposes: [
      'Create and manage your child’s student account and profile.',
      'Register your child for olympiads and mock tests and run the exams.',
      'Webcam-based proctoring while your child takes an exam, where the exam requires it.',
      'Calculate, store and show your child’s results, ranks and certificates.',
      'Send you and your child exam-related communication.',
    ],
    dataCollected: [
      'Name, date of birth, class, section, roll number and school.',
      'Parent/guardian name, relation, mobile number and email.',
      'Aadhaar number, only if provided (stored encrypted).',
      'Profile photo, if uploaded.',
      'Exam answers, scores and results.',
      'Camera feed during proctored exams.',
    ],
    commitments: [
      'We do not track or monitor your child’s behaviour for advertising, and we do not show targeted advertising to children.',
      'We do not sell your child’s personal data.',
      'We use the data only for the purposes listed above.',
      'Sensitive fields such as Aadhaar and guardian contact details are encrypted at rest.',
    ],
    rights: [
      'You can withdraw this consent at any time using the link sent to you; your child’s access to exams will stop.',
      'You can ask to access, correct or erase your child’s data.',
      'You can raise a grievance with us, and with the Data Protection Board of India.',
    ],
    contactEmail: process.env.PRIVACY_CONTACT_EMAIL?.trim() || null,
  };
}
