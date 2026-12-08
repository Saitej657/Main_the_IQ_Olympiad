import type { Metadata } from "next";
import { ParentalConsentClient } from "./ParentalConsentClient";

// The URL contains a secret token: keep it out of search engines and Referer headers.
export const metadata: Metadata = {
  title: "Parental Consent | The IQ Olympiad",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};

interface PageProps {
  params: Promise<{ token: string }>;
}

export default async function ParentalConsentPage({ params }: PageProps) {
  const { token } = await params;
  return <ParentalConsentClient token={token} />;
}
