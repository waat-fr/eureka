"use client";

import { DueMark } from "@/components/atoms/DueMark";
import { LevelMark } from "@/components/atoms/LevelMark";
import { OwnerMark } from "@/components/atoms/OwnerMark";
import { PoleMark } from "@/components/atoms/PoleMark";
import { SecurityCategoryMark } from "@/components/atoms/SecurityCategoryMark";
import { TestProgressBar } from "@/components/atoms/TestProgressBar";
import { nextDue, testProgress } from "@/lib/usages/schedule";
import { caseCategory } from "@/lib/usages/category";
import { caseGain, hours } from "@/lib/usages/gain";
import type { UsageCase } from "@/lib/usages/model";
import { cardMark } from "@/lib/usages/pipeline";

interface UsageCardProps {
  usage: UsageCase;
  today: string;
  isOpen?: boolean;
  isDragging?: boolean;
  onOpen?: (id: string) => void;
}

/**
 * A use case on the board: what it is, where it comes from, what it gives
 * back, and what is waited for on it. Read like a project card of the
 * Kanban, so a reader of Ganesh is at home.
 */
export function UsageCard({
  usage,
  today,
  isOpen,
  isDragging,
  onOpen,
}: UsageCardProps) {
  const due = nextDue(usage);
  const progress = testProgress(usage, today);
  const gain = usage.targets.length > 0 ? caseGain(usage) : null;
  const mark = cardMark(usage);

  return (
    <article
      onClick={() => !isDragging && onOpen?.(usage.id)}
      className={[
        "group rounded-lg border bg-white p-3 shadow-xs transition-shadow",
        onOpen && !isDragging ? "cursor-pointer" : "",
        isDragging
          ? "border-[#2533EC] shadow-lg"
          : isOpen
            ? "border-[#2533EC] ring-2 ring-[#2533EC]/15"
            : "border-slate-300 hover:border-slate-500 hover:shadow-sm",
      ].join(" ")}
    >
      <p className="text-[11px] tabular-nums text-slate-400">{usage.id}</p>
      <h3 className="text-sm font-medium text-slate-900">
        {onOpen && !isDragging ? (
          <button
            type="button"
            onClick={(event) => {
              event.stopPropagation();
              onOpen(usage.id);
            }}
            className="cursor-pointer text-left hover:underline"
          >
            {usage.name}
          </button>
        ) : (
          usage.name
        )}
      </h3>

      <div className="mt-2 flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs">
        {mark && (
          <span className="flex items-center gap-1.5 font-medium text-slate-700">
            <span aria-hidden className={`size-2 shrink-0 rounded-full ${mark.dot}`} />
            {mark.label}
          </span>
        )}
        <PoleMark pole={usage.pole} />
        <LevelMark level={usage.level} />
        <SecurityCategoryMark category={caseCategory(usage)} />
      </div>

      {progress && (
        <div className="mt-2.5">
          <TestProgressBar progress={progress} adjusted={usage.test.adjusted} />
        </div>
      )}

      <div className="mt-2.5 flex items-center gap-2">
        <div className="min-w-0 flex-1">
          <OwnerMark owner={usage.owner} />
        </div>
        <span
          className={`shrink-0 text-xs tabular-nums ${gain !== null ? "font-semibold text-slate-900" : "text-slate-300"}`}
        >
          {gain !== null ? `${hours(gain)} h/mois` : "· h/mois"}
        </span>
      </div>

      {due && !progress && (
        <div className="mt-2">
          <DueMark due={due} />
        </div>
      )}
    </article>
  );
}
