"use client";

import { SHARES, type Share } from "@/lib/use-automation-share";

interface AutomationSharePickerProps {
  value: number | null;
  disabled?: boolean;
  onPick: (share: Share) => void;
}

/** Five steps, from nothing to 40 % of the month: a scale, never a free figure. */
export function AutomationSharePicker({
  value,
  disabled,
  onPick,
}: AutomationSharePickerProps) {
  return (
    <div role="radiogroup" aria-label="Part du mois" className="flex gap-1.5">
      {SHARES.map((share) => (
        <button
          key={share}
          type="button"
          role="radio"
          aria-checked={value === share}
          disabled={disabled}
          onClick={() => onPick(share)}
          className={`flex-1 cursor-pointer rounded-md border py-1.5 text-sm tabular-nums transition-colors disabled:cursor-wait disabled:opacity-50 ${
            value === share
              ? "border-[#2533EC] bg-[#EEEFFD] font-semibold text-[#2533EC]"
              : "border-slate-300 text-slate-700 hover:border-[#2533EC]"
          }`}
        >
          {share}&nbsp;%
        </button>
      ))}
    </div>
  );
}
