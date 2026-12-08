"use client";

import { useDraggable, useDroppable } from "@dnd-kit/core";
import { ChevronsLeftRight, X } from "lucide-react";

import { UsageCard } from "@/components/molecules/UsageCard";
import {
  EXIT_STATUSES,
  STATUSES,
  type UsageCase,
  type UsageStatus,
} from "@/lib/usages/model";
import { PHASES, type Phase } from "@/lib/usages/pipeline";

interface DraggableUsageCardProps {
  usage: UsageCase;
  today: string;
  isOpen: boolean;
  canDrag: boolean;
  onOpen: (id: string) => void;
}

/**
 * A card grabbed anywhere, as on the Kanban: the board only takes it once the
 * pointer has travelled a few pixels, so a click still opens the case.
 */
function DraggableUsageCard({
  usage,
  today,
  isOpen,
  canDrag,
  onOpen,
}: DraggableUsageCardProps) {
  const { setNodeRef, attributes, listeners, isDragging } = useDraggable({
    id: usage.id,
    disabled: !canDrag,
  });
  return (
    <li
      ref={setNodeRef}
      {...attributes}
      {...listeners}
      className={isDragging ? "opacity-40" : undefined}
    >
      <UsageCard usage={usage} today={today} isOpen={isOpen} onOpen={onOpen} />
    </li>
  );
}

interface UsageBoardColumnProps {
  /** A phase, or « exit » for the folded column the cases leave through. */
  id: Phase | "exit";
  cards: UsageCase[];
  today: string;
  openId: string | null;
  canDrag: boolean;
  filtered: boolean;
  onOpen: (id: string) => void;
  /** The exits only: whether the column is unfolded, and how to fold it. */
  folded?: boolean;
  onToggle?: () => void;
}

/** The ways out, and a case once handed to Engineering when there is one. */
const exitGroups = (cards: UsageCase[]): UsageStatus[] =>
  cards.some((one) => one.status === "project")
    ? [...EXIT_STATUSES, "project"]
    : [...EXIT_STATUSES];

export function UsageBoardColumn({
  id,
  cards,
  today,
  openId,
  canDrag,
  filtered,
  onOpen,
  folded,
  onToggle,
}: UsageBoardColumnProps) {
  const { setNodeRef, isOver } = useDroppable({ id });
  const isExit = id === "exit";
  const phase = PHASES.find((one) => one.id === id);
  const label = phase?.label ?? "Sorties";
  const dot = phase?.dot ?? "bg-slate-300";
  const frame = isOver
    ? "border-[#2533EC] bg-[#DCDEFB]"
    : "border-slate-300 bg-[#EEEFFD]";

  if (isExit && folded)
    return (
      <section
        ref={setNodeRef}
        aria-label={label}
        className={`flex h-full w-12 shrink-0 flex-col items-center gap-3 rounded-xl border py-3 transition-colors ${frame}`}
      >
        <button
          type="button"
          onClick={onToggle}
          aria-label="Déplier les sorties"
          className="cursor-pointer rounded p-1 text-slate-500 hover:bg-white hover:text-slate-800"
        >
          <ChevronsLeftRight className="size-4" aria-hidden />
        </button>
        <span className="text-xs tabular-nums text-slate-500">{cards.length}</span>
        <span className="text-sm font-medium text-slate-700 [writing-mode:vertical-rl] rotate-180">
          Abandonnés, fusionnés, retirés
        </span>
      </section>
    );

  return (
    <section
      aria-label={label}
      className={`flex h-full max-w-96 min-w-72 flex-1 flex-col rounded-xl border transition-colors ${frame}`}
    >
      <header className="flex shrink-0 items-center justify-between gap-2 px-3 pt-3 pb-2">
        <h2 className="flex items-center gap-2 text-sm font-medium text-slate-700">
          <span aria-hidden className={`size-2.5 shrink-0 rounded-full ${dot}`} />
          {label}
        </h2>
        <span className="flex items-center gap-1 text-xs tabular-nums text-slate-400">
          {cards.length}
          {isExit && (
            <button
              type="button"
              onClick={onToggle}
              aria-label="Replier les sorties"
              className="cursor-pointer rounded p-0.5 text-slate-500 hover:bg-white hover:text-slate-800"
            >
              <X className="size-3.5" aria-hidden />
            </button>
          )}
        </span>
      </header>

      <ul
        ref={setNodeRef}
        className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto px-2 pb-2"
      >
        {isExit
          ? exitGroups(cards).map((status) => {
              const group = cards.filter((one) => one.status === status);
              return [
                <li
                  key={status}
                  className="px-1 pt-1 text-[11px] font-medium tracking-wide text-slate-500 uppercase"
                >
                  {STATUSES[status].label} · {group.length}
                </li>,
                ...group.map((one) => (
                  <DraggableUsageCard
                    key={one.id}
                    usage={one}
                    today={today}
                    isOpen={openId === one.id}
                    canDrag={canDrag}
                    onOpen={onOpen}
                  />
                )),
              ];
            })
          : cards.map((one) => (
              <DraggableUsageCard
                key={one.id}
                usage={one}
                today={today}
                isOpen={openId === one.id}
                canDrag={canDrag}
                onOpen={onOpen}
              />
            ))}
        {cards.length === 0 && !isExit && (
          <li className="px-1 py-6 text-center text-xs text-slate-400">
            {filtered ? "Aucun cas ne répond aux filtres" : "Aucun cas"}
          </li>
        )}
      </ul>
    </section>
  );
}
