"use client";

import { useState } from "react";

import { CountBar } from "@/components/atoms/CountBar";
import { useAutomationShareReport, SHARES } from "@/lib/use-automation-share";
import { lastMonths, longMonth } from "@/lib/usages/dates";
import { CHOICE } from "@/lib/usages/field";

interface AutomationShareReportProps {
  today: string;
}

/**
 * What the champions said of their month: how many answered, the average
 * share, how the answers spread, and each champion's own — the reading the
 * super champion holds against the 10 to 20 % the mission sets aside.
 */
export function AutomationShareReport({ today }: AutomationShareReportProps) {
  const months = lastMonths(today, 6).reverse();
  const [month, setMonth] = useState(months[0]);
  const report = useAutomationShareReport(month, true);
  const most = report
    ? Math.max(...SHARES.map((share) => report.distribution[share] ?? 0), 1)
    : 1;

  return (
    <section className="flex flex-col gap-3 rounded-lg border border-slate-200 px-4 py-3">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-semibold text-slate-900">
          Temps des champions sur l&apos;IA et l&apos;automatisation
        </h2>
        <select
          className={CHOICE}
          value={month}
          aria-label="Mois"
          onChange={(event) => setMonth(event.target.value)}
        >
          {months.map((one) => (
            <option key={one} value={one}>
              {longMonth(one)} {one.slice(0, 4)}
            </option>
          ))}
        </select>
      </header>

      {!report ? (
        <p className="text-sm text-slate-500">Chargement…</p>
      ) : (
        <div className="grid grid-cols-[repeat(auto-fit,minmax(240px,1fr))] gap-4">
          <div>
            <p className="text-xl font-semibold tabular-nums text-slate-900">
              {report.average === null ? "·" : `${Math.round(report.average)} %`}
            </p>
            <p className="text-xs text-slate-500">
              en moyenne · {report.answered} réponse{report.answered > 1 ? "s" : ""} sur{" "}
              {report.champions} champion{report.champions > 1 ? "s" : ""}
            </p>
            <div className="mt-2 flex flex-col gap-1.5">
              {SHARES.map((share) => (
                <CountBar
                  key={share}
                  label={`${share} %`}
                  count={report.distribution[share] ?? 0}
                  max={most}
                />
              ))}
            </div>
          </div>
          <ul className="flex flex-col text-sm">
            {report.answers.length === 0 && (
              <li className="text-slate-500">
                Personne n&apos;a encore répondu pour ce mois.
              </li>
            )}
            {report.answers.map((answer) => (
              <li
                key={answer.user?.id ?? answer.answered_at}
                className="flex justify-between border-b border-slate-100 py-1 last:border-0"
              >
                <span className="text-slate-700">
                  {answer.user?.display_name ?? "Compte supprimé"}
                </span>
                <span className="font-semibold tabular-nums text-slate-900">
                  {answer.share}&nbsp;%
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
