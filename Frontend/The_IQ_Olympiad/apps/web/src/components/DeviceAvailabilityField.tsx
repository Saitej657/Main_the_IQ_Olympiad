"use client";

import { useEffect, useRef, useState } from "react";
import { Check, ChevronDown, Laptop, Smartphone, Tablet } from "lucide-react";

const DEVICE_OPTIONS = [
  { value: "Laptop", label: "Laptop", Icon: Laptop },
  { value: "Mobile", label: "Mobile", Icon: Smartphone },
  { value: "Tab", label: "Tab", Icon: Tablet },
] as const;

interface DeviceAvailabilityFieldProps {
  hasDevice: string;
  deviceTypes: string[];
  onChangeHasDevice: (value: string) => void;
  onChangeDeviceTypes: (devices: string[]) => void;
}

/**
 * Renders "Do you have laptop, mobile or tab?" Yes/No radios, revealing
 * a multi-select dropdown (Laptop, Mobile, Tab) when Yes is chosen.
 */
export function DeviceAvailabilityField({
  hasDevice,
  deviceTypes,
  onChangeHasDevice,
  onChangeDeviceTypes,
}: DeviceAvailabilityFieldProps) {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!isOpen) return;

    const handleClickOutside = (e: MouseEvent) => {
      if (
        containerRef.current &&
        !containerRef.current.contains(e.target as Node)
      ) {
        setIsOpen(false);
      }
    };

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setIsOpen(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    window.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [isOpen]);

  const toggleDevice = (device: string) => {
    const exists = deviceTypes.includes(device);
    const next = exists
      ? deviceTypes.filter((item) => item !== device)
      : [...deviceTypes, device];
    onChangeDeviceTypes(next);
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-5 items-start">
      <div>
        <label className="block text-xs sm:text-sm font-bold text-slate-800 mb-3">
          Do you have laptop, mobile or tab?
        </label>
        <div className="flex items-center space-x-6 pt-1">
          <label className="inline-flex items-center space-x-2 cursor-pointer text-sm font-medium text-slate-700">
            <input
              type="radio"
              name="hasDevice"
              value="Yes"
              checked={hasDevice === "Yes"}
              onChange={() => onChangeHasDevice("Yes")}
              className="w-4 h-4 text-purple-600 border-slate-300"
            />
            <span>Yes</span>
          </label>
          <label className="inline-flex items-center space-x-2 cursor-pointer text-sm font-medium text-slate-700">
            <input
              type="radio"
              name="hasDevice"
              value="No"
              checked={hasDevice === "No"}
              onChange={() => {
                setIsOpen(false);
                onChangeHasDevice("No");
                onChangeDeviceTypes([]);
              }}
              className="w-4 h-4 text-purple-600 border-slate-300"
            />
            <span>No</span>
          </label>
        </div>
      </div>

      {hasDevice === "Yes" && (
        <div ref={containerRef} className="relative">
          <label className="block text-xs sm:text-sm font-bold text-slate-800 mb-2">
            Select device(s)
          </label>
          <button
            type="button"
            aria-haspopup="listbox"
            aria-expanded={isOpen}
            onClick={() => setIsOpen((prev) => !prev)}
            className="w-full bg-white border border-slate-200 rounded-xl px-4 py-2.5 text-sm font-semibold text-slate-800 flex items-center justify-between gap-2 focus:outline-none focus:ring-2 focus:ring-purple-500/20 focus:border-purple-500 transition-all cursor-pointer"
          >
            {deviceTypes.length > 0 ? (
              <span className="truncate text-slate-800">
                {deviceTypes.join(", ")}
              </span>
            ) : (
              <span className="text-slate-400 font-normal">
                Select device(s)
              </span>
            )}
            <ChevronDown
              className={`w-4 h-4 text-slate-500 shrink-0 transition-transform duration-150 ${
                isOpen ? "rotate-180" : ""
              }`}
            />
          </button>

          {isOpen && (
            <div
              role="listbox"
              aria-multiselectable="true"
              className="absolute left-0 right-0 mt-1.5 z-30 bg-white border border-slate-200 rounded-xl shadow-lg py-1.5"
            >
              {DEVICE_OPTIONS.map(({ value, label, Icon }) => {
                const selected = deviceTypes.includes(value);
                return (
                  <button
                    key={value}
                    type="button"
                    role="option"
                    aria-selected={selected}
                    onClick={() => toggleDevice(value)}
                    className={`w-full px-4 py-2.5 text-sm font-medium flex items-center justify-between transition-colors cursor-pointer ${
                      selected
                        ? "bg-purple-50/80 text-[#3B1EAE] font-semibold"
                        : "text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    <span className="flex items-center gap-2.5">
                      <Icon className="w-4 h-4" />
                      <span>{label}</span>
                    </span>
                    <span
                      className={`w-4 h-4 rounded-sm flex items-center justify-center border ${
                        selected
                          ? "bg-[#6332ec] border-[#6332ec] text-white"
                          : "border-slate-300 bg-white"
                      }`}
                    >
                      {selected && <Check className="w-3 h-3 stroke-[3]" />}
                    </span>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
