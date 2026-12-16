"use client";

import { useState } from "react";
import { ChevronDown } from "lucide-react";

export interface SelectOption {
  value: string;
  label: string;
}

interface CustomSelectFieldProps {
  value: string;
  onChange: (value: string) => void;
  options: Array<string | SelectOption>;
  placeholder: string;
  emptyOptionValue?: string;
  customPlaceholder?: string;
  customOptionLabel?: string;
  required?: boolean;
  selectClassName: string;
  inputClassName: string;
  chevronClassName?: string;
}

const CUSTOM_OPTION_VALUE = "__custom__";

/**
 * Select dropdown that supports an "Other (Custom)" option revealing a
 * free-text input whose value writes directly back to the same field.
 */
export function CustomSelectField({
  value,
  onChange,
  options,
  placeholder,
  emptyOptionValue = "",
  customPlaceholder = "Enter custom value",
  customOptionLabel = "Other (Custom)",
  required = false,
  selectClassName,
  inputClassName,
  chevronClassName = "w-4 h-4 text-slate-500 absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none",
}: CustomSelectFieldProps) {
  const normalizedOptions: SelectOption[] = options.map((opt) =>
    typeof opt === "string" ? { value: opt, label: opt } : opt
  );
  const isPresetValue = normalizedOptions.some((opt) => opt.value === value);
  const [isCustomMode, setIsCustomMode] = useState(false);

  const isEmptyValue = value === emptyOptionValue;
  const showCustomInput =
    isCustomMode || (!isEmptyValue && value !== "" && !isPresetValue);
  const selectValue = showCustomInput
    ? CUSTOM_OPTION_VALUE
    : isEmptyValue
    ? emptyOptionValue
    : value;

  const handleSelectChange = (nextValue: string) => {
    if (nextValue === CUSTOM_OPTION_VALUE) {
      setIsCustomMode(true);
      if (isEmptyValue || value === "" || isPresetValue) {
        onChange("");
      }
      return;
    }
    setIsCustomMode(false);
    onChange(nextValue);
  };

  return (
    <div className="space-y-2">
      <div className="relative">
        <select
          value={selectValue}
          onChange={(e) => handleSelectChange(e.target.value)}
          className={selectClassName}
          required={required}
        >
          <option value={emptyOptionValue}>{placeholder}</option>
          {normalizedOptions.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
          <option value={CUSTOM_OPTION_VALUE}>{customOptionLabel}</option>
        </select>
        <ChevronDown className={chevronClassName} />
      </div>

      {showCustomInput && (
        <input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={customPlaceholder}
          className={inputClassName}
          required={required}
          autoFocus={isCustomMode}
        />
      )}
    </div>
  );
}
