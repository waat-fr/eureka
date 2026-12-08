import { CATEGORIES, type SecurityCategory } from "@/lib/usages/model";

interface SecurityCategoryMarkProps {
  category: SecurityCategory | null;
  withLabel?: boolean;
  large?: boolean;
}

const RINGS: Record<SecurityCategory, string> = {
  A: "border-[#2533EC] text-[#2533EC]",
  B: "border-[#6265EE] text-[#6265EE]",
  C: "border-amber-500 text-amber-700",
  D: "border-red-600 text-red-700",
};

/**
 * What happens if the result is wrong (S1.1): a letter in a ring, a shape no
 * other mark on the card carries.
 */
export function SecurityCategoryMark({
  category,
  withLabel,
  large,
}: SecurityCategoryMarkProps) {
  if (!category) return null;
  const size = large ? "size-9 text-lg" : "size-[18px] text-[11px]";
  return (
    <span
      className="flex items-center gap-1.5 text-slate-700"
      title={`Catégorie ${category} · ${CATEGORIES[category]}`}
    >
      <span
        className={`inline-flex shrink-0 items-center justify-center rounded-md border-[1.5px] font-bold ${size} ${RINGS[category]}`}
      >
        {category}
      </span>
      {withLabel && <span>{CATEGORIES[category]}</span>}
    </span>
  );
}
