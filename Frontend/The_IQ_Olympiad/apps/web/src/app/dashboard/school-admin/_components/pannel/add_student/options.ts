export const BLOOD_GROUP_OPTIONS = [
  "A+",
  "A-",
  "B+",
  "B-",
  "O+",
  "O-",
  "AB+",
  "AB-",
] as const;

const ROMAN_TO_NUMBER: Record<string, number> = {
  I: 1,
  II: 2,
  III: 3,
  IV: 4,
  V: 5,
  VI: 6,
  VII: 7,
  VIII: 8,
  IX: 9,
  X: 10,
  XI: 11,
  XII: 12,
};

/**
 * Normalizes numeric ("9") or Roman numeral ("IX", "Class IX") class names
 * to "Class 1".."Class 12", preserving custom class names unchanged.
 */
export function normalizeClassName(raw: unknown): string {
  const str = String(raw ?? "").trim();
  if (!str) return "";
  const stripped = str.replace(/^class\s+/i, "").trim();
  if (/^(1[0-2]|[1-9])$/.test(stripped)) {
    return `Class ${stripped}`;
  }
  const romanNum = ROMAN_TO_NUMBER[stripped.toUpperCase()];
  if (romanNum !== undefined) {
    return `Class ${romanNum}`;
  }
  return str;
}

export const CLASS_OPTIONS = Array.from({ length: 12 }, (_, i) => ({
  value: `Class ${i + 1}`,
  label: `Class ${i + 1}`,
}));

export const SECTION_OPTIONS = [
  { value: "A", label: "Section A" },
  { value: "B", label: "Section B" },
  { value: "C", label: "Section C" },
] as const;

export const RELATIONSHIP_OPTIONS = ["Father", "Mother", "Guardian"] as const;
