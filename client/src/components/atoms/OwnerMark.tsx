interface OwnerMarkProps {
  owner: string;
  compact?: boolean;
}

const initialsOf = (owner: string) =>
  owner === "Engineering"
    ? "EN"
    : owner
        .split(/[\s,]+/)
        .filter(Boolean)
        .map((word) => word[0])
        .join("")
        .slice(0, 2)
        .toUpperCase();

/** Who answers for the case: a role, never a person's name, in the mock-up. */
export function OwnerMark({ owner, compact }: OwnerMarkProps) {
  return (
    <span
      className="flex min-w-0 items-center gap-1.5 text-xs text-slate-600"
      title={owner}
    >
      <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-[#EEEFFD] text-[10px] font-semibold text-[#2533EC]">
        {initialsOf(owner)}
      </span>
      {!compact && <span className="truncate">{owner}</span>}
    </span>
  );
}
