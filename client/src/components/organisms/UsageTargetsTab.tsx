"use client";

import { Plus } from "lucide-react";

import { CountBar } from "@/components/atoms/CountBar";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { usageActions } from "@/lib/use-usages";
import { shortMonth } from "@/lib/usages/dates";
import { CHOICE, READING } from "@/lib/usages/field";
import { caseGain, expectedCaseGain, hours, targetGain } from "@/lib/usages/gain";
import {
  CONFIDENCE,
  type Confidence,
  type Period,
  type Target,
  type UsageCase,
} from "@/lib/usages/model";
import { TABLE_FRAME, TABLE_HEADER, STRONG_SEPARATOR } from "@/lib/table-frame";

interface UsageTargetsTabProps {
  usage: UsageCase;
  editable: boolean;
}

const NUMBER =
  "h-7 w-16 rounded border border-slate-300 px-1.5 text-right text-sm tabular-nums disabled:bg-slate-50";

/** One line per population the case serves, and what each gives back (P1). */
export function UsageTargetsTab({ usage, editable }: UsageTargetsTabProps) {
  const gain = caseGain(usage);
  const expected = expectedCaseGain(usage);
  const edit = (index: number, fields: Partial<Target>) =>
    usageActions.edit(usage.id, (one) => Object.assign(one.targets[index], fields));
  const number = (index: number, key: keyof Target, value: number | null) => (
    <input
      type="number"
      className={NUMBER}
      disabled={!editable}
      value={value ?? ""}
      onChange={(event) =>
        edit(index, {
          [key]: event.target.value === "" ? null : Number(event.target.value),
        } as Partial<Target>)
      }
    />
  );

  if (usage.targets.length === 0 && !editable)
    return (
      <p className="text-sm text-slate-500">Aucune cible renseignée pour le moment.</p>
    );

  return (
    <div className="flex flex-col gap-4">
      <div className="grid grid-cols-2 gap-3">
        <div className={READING}>
          <p className="text-xs text-slate-500">Gain réalisé</p>
          <p className="text-xl font-semibold tabular-nums text-slate-900">
            {hours(gain)} h/mois
          </p>
          <p className="text-xs text-slate-500">
            {expected > 0
              ? `${Math.round((gain / expected) * 100)} % de l'attendu`
              : "Pas d'attendu"}
            {gain < 2 && usage.targets.length > 0 && " · sous le seuil"}
          </p>
        </div>
        <div className="flex flex-col justify-center gap-2 rounded-lg border border-slate-200 px-3 py-2.5">
          <CountBar
            label={`Attendu · ${hours(expected)} h`}
            count={Math.round(expected * 10) / 10}
            max={Math.max(gain, expected)}
          />
          <CountBar
            label={`Réalisé · ${hours(gain)} h`}
            count={Math.round(gain * 10) / 10}
            max={Math.max(gain, expected)}
          />
        </div>
      </div>

      <div className="overflow-x-auto [&_[data-slot=table-container]]:overflow-visible">
        <Table className={`border-separate border-spacing-0 ${TABLE_FRAME}`}>
          <TableHeader className={TABLE_HEADER}>
            <TableRow>
              <TableHead className={STRONG_SEPARATOR}>Cible</TableHead>
              <TableHead className="text-right">Pers.</TableHead>
              <TableHead>Fréquence</TableHead>
              <TableHead className="text-right">Min. avant / après</TableHead>
              <TableHead className="text-right">Abo. %</TableHead>
              <TableHead>Confiance</TableHead>
              <TableHead className="text-right">Compteur</TableHead>
              <TableHead className="text-right">h/mois</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {usage.targets.map((target, index) => (
              <TableRow key={index} className="bg-slate-50">
                <TableCell className={`bg-white ${STRONG_SEPARATOR}`}>
                  <input
                    className="h-7 w-40 rounded border border-slate-300 px-1.5 text-sm disabled:bg-slate-50"
                    disabled={!editable}
                    value={target.name}
                    onChange={(event) => edit(index, { name: event.target.value })}
                  />
                </TableCell>
                <TableCell className="text-right">
                  {number(index, "people", target.people)}
                </TableCell>
                <TableCell className="whitespace-nowrap">
                  {number(index, "frequency", target.frequency)}{" "}
                  <select
                    className={CHOICE}
                    disabled={!editable}
                    value={target.period}
                    onChange={(event) =>
                      edit(index, { period: event.target.value as Period })
                    }
                  >
                    <option value="day">/ jour</option>
                    <option value="week">/ semaine</option>
                    <option value="month">/ mois</option>
                  </select>
                </TableCell>
                <TableCell className="text-right whitespace-nowrap">
                  {number(index, "minutesBefore", target.minutesBefore)}{" "}
                  {number(index, "minutesAfter", target.minutesAfter)}
                </TableCell>
                <TableCell className="text-right">
                  <input
                    type="number"
                    className={NUMBER}
                    disabled={!editable}
                    value={Math.round(target.completionRate * 100)}
                    onChange={(event) =>
                      edit(index, { completionRate: Number(event.target.value) / 100 })
                    }
                  />
                </TableCell>
                <TableCell>
                  <select
                    className={CHOICE}
                    disabled={!editable}
                    value={target.confidence}
                    onChange={(event) =>
                      edit(index, { confidence: event.target.value as Confidence })
                    }
                  >
                    {(Object.keys(CONFIDENCE) as Confidence[]).map((one) => (
                      <option key={one} value={one}>
                        {CONFIDENCE[one].label}
                      </option>
                    ))}
                  </select>
                </TableCell>
                <TableCell className="text-right tabular-nums text-slate-600">
                  {target.counter ?? "·"}
                </TableCell>
                <TableCell className="text-right font-semibold tabular-nums">
                  {hours(targetGain(target))}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      {editable && (
        <div>
          <Button
            variant="outline"
            className="cursor-pointer"
            onClick={() =>
              usageActions.addTarget(usage.id, {
                name: "Nouvelle cible",
                people: 1,
                frequency: 1,
                period: "month",
                perPerson: false,
                minutesBefore: 30,
                minutesAfter: 10,
                completionRate: 0.8,
                confidence: "estimated",
                expectedFrequency: 1,
                expectedMinutesSaved: 20,
                counter: null,
              })
            }
          >
            <Plus aria-hidden />
            Ajouter une cible
          </Button>
        </div>
      )}

      <section className="flex flex-col gap-1">
        <h3 className="text-sm font-semibold text-slate-900">Exécutions remontées</h3>
        {Object.keys(usage.executionsByMonth).length === 0 ? (
          <p className="text-sm text-slate-500">
            Aucune exécution remontée. Un skill ou une automatisation les déclare avec
            une clé d&apos;API, ou par le MCP.
          </p>
        ) : (
          <p className="flex flex-wrap gap-x-4 gap-y-1 text-sm tabular-nums text-slate-700">
            {Object.entries(usage.executionsByMonth).map(([month, count]) => (
              <span key={month}>
                {shortMonth(month)} {month.slice(0, 4)} :{" "}
                <span className="font-semibold text-slate-900">{count}</span>
              </span>
            ))}
          </p>
        )}
      </section>

      <p className="text-xs text-slate-500">
        Gain = utilisations par mois × (avant moins après) ÷ 60 × aboutissement ×
        confiance (mesuré 1, estimé 0,75, déclaré 0,5). Le compteur du mois, lu dans le
        journal d&apos;exécution, remplace la fréquence estimée.
      </p>
    </div>
  );
}
