"use client";

import { useState } from "react";

import { SheetSectionTitle } from "@/components/atoms/SheetSectionTitle";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { usageActions } from "@/lib/use-usages";
import { useUsageTime } from "@/lib/use-usage-time";
import { lastMonths, shortMonth } from "@/lib/usages/dates";
import { CHOICE, PRIMARY, READING } from "@/lib/usages/field";
import { hours } from "@/lib/usages/gain";
import type { UsageCase } from "@/lib/usages/model";

interface UsageTimeTabProps {
  usage: UsageCase;
  today: string;
  /** A manager on any case, a champion on their own: one's own hours only. */
  canDeclare: boolean;
}

const monthLabel = (month: string) => `${shortMonth(month)} ${month.slice(0, 4)}`;

/**
 * The time a case costs: hours spent building, testing and keeping it up,
 * declared by month by whoever spent them. It is what the return on cost
 * weighs the hours given back against.
 */
export function UsageTimeTab({ usage, today, canDeclare }: UsageTimeTabProps) {
  const { entries, isLoading } = useUsageTime(usage.id);
  const months = lastMonths(today, 6).reverse();
  const [month, setMonth] = useState(months[0]);
  const [spent, setSpent] = useState("");
  const [note, setNote] = useState("");
  const value = Number(spent.replace(",", "."));
  const valid = spent !== "" && value >= 0 && Number.isInteger(value * 4);

  return (
    <div className="flex flex-col gap-5">
      <div className={READING}>
        <p className="text-xs text-slate-500">Temps passé sur le cas</p>
        <p className="text-xl font-semibold tabular-nums text-slate-900">
          {hours(usage.timeSpentHours)} h
        </p>
        <p className="text-xs text-slate-500">
          Construction, test et maintenance, tous mois confondus
        </p>
      </div>

      {canDeclare && (
        <section className="flex flex-col gap-2">
          <SheetSectionTitle>Déclarer mon temps</SheetSectionTitle>
          <div className="flex flex-wrap items-center gap-2">
            <select
              className={CHOICE}
              value={month}
              onChange={(event) => setMonth(event.target.value)}
              aria-label="Mois"
            >
              {months.map((one) => (
                <option key={one} value={one}>
                  {monthLabel(one)}
                </option>
              ))}
            </select>
            <span className="flex items-center gap-1.5 text-sm text-slate-600">
              <Input
                aria-label="Heures"
                inputMode="decimal"
                className="w-20"
                value={spent}
                placeholder="0"
                onChange={(event) => setSpent(event.target.value)}
              />
              h
            </span>
            <Input
              aria-label="Note"
              className="min-w-40 flex-1"
              value={note}
              placeholder="Ce qui a été fait (facultatif)"
              onChange={(event) => setNote(event.target.value)}
            />
            <Button
              className={PRIMARY}
              disabled={!valid}
              onClick={async () => {
                await usageActions.declareTime(usage.id, month, value, note);
                setSpent("");
                setNote("");
              }}
            >
              Enregistrer
            </Button>
          </div>
          <p className="text-xs text-slate-500">
            Par quart d&apos;heure. Déclarer de nouveau un mois remplace ce qui y était.
          </p>
        </section>
      )}

      <section>
        <SheetSectionTitle>Déclaré</SheetSectionTitle>
        {isLoading && <p className="pt-2 text-sm text-slate-500">Chargement…</p>}
        {!isLoading && entries.length === 0 && (
          <p className="pt-2 text-sm text-slate-500">Aucun temps déclaré sur ce cas.</p>
        )}
        <ul className="flex flex-col">
          {entries.map((entry) => (
            <li
              key={`${entry.month}-${entry.user?.id ?? "nobody"}`}
              className="flex items-baseline gap-3 border-b border-slate-100 py-2 text-sm last:border-0"
            >
              <span className="w-24 shrink-0 text-slate-500">
                {monthLabel(entry.month)}
              </span>
              <span className="min-w-0 flex-1">
                <span className="font-medium text-slate-900">
                  {entry.user?.display_name ?? "Compte supprimé"}
                </span>
                {entry.note && <span className="text-slate-500"> · {entry.note}</span>}
              </span>
              <span className="shrink-0 font-semibold tabular-nums text-slate-900">
                {hours(entry.hours)} h
              </span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
