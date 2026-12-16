"use client";

import { DeviceAvailabilityField } from "@/components/DeviceAvailabilityField";
import { SectionProps } from "./types";

export function AdditionalInfoSection({ formData, handleChange }: SectionProps) {
  return (
    <div className="bg-white rounded-3xl p-6 sm:p-8 border border-slate-200/80 shadow-xs space-y-6">
      <h2 className="text-h2 font-bold text-[#1E1B4B]">Additional Information</h2>

      <DeviceAvailabilityField
        hasDevice={formData.hasDevice}
        deviceTypes={formData.deviceTypes}
        onChangeHasDevice={(val) => handleChange("hasDevice", val)}
        onChangeDeviceTypes={(devices) => handleChange("deviceTypes", devices)}
      />
    </div>
  );
}
