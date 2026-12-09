"use client";

import { useState } from "react";

import { SheetRow } from "@/components/atoms/SheetRow";
import { SheetSectionTitle } from "@/components/atoms/SheetSectionTitle";
import { TestProgressBar } from "@/components/atoms/TestProgressBar";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { usageActions } from "@/lib/use-usages";
import { testProgress } from "@/lib/usages/schedule";
import { daysBetween, longDate } from "@/lib/usages/dates";
import { PRIMARY, READING } from "@/lib/usages/field";
import { CRITERIA, RECOMMEND_CHECKS } from "@/lib/usages/measures";
import {
  LEVEL_TEST,
  type TestDecision,
  type TestRun,
  type UsageCase,
} from "@/lib/usages/model";

interface UsageTestTabProps {
  usage: UsageCase;
  today: string;
  editable: boolean;
  /** The decision a card dropped on a column already names. */
  proposed: TestDecision | null;
}

const DECISIONS: [TestDecision, string][] = [
  ["keep", "Garder"],
  ["recommend", "Recommander"],
  ["adjust", "Ajuster"],
  ["abandon", "Abandonner"],
];

const toggle = (list: number[], index: number) =>
  list.includes(index) ? list.filter((one) => one !== index) : [...list, index];

/** Criteria written before, a bounded length, one decision at the end (U1.4). */
export function UsageTestTab({ usage, today, editable, proposed }: UsageTestTabProps) {
  const [chosen, choose] = useState<TestDecision | null>(proposed);
  const t = usage.test;
  const edit = (fields: Partial<TestRun>) =>
    usageActions.edit(usage.id, (one) => Object.assign(one.test, fields));

  if (!t.start || !t.end)
    return (
      <p className="text-sm text-slate-500">
        Pas encore en test. Glissez la carte dans « En test » une fois le point de
        passage complet.
      </p>
    );

  const closed = usage.status !== "testing";
  const progress = testProgress(usage, today);
  const level = usage.level;
  const span = level ? LEVEL_TEST[level].days : null;
  const length = daysBetween(t.start, t.end);
  const outOfRange =
    span && !t.adjusted && (length < span[0] - 1 || length > span[1] + 1);
  const blocked =
    !chosen ||
    t.reason.trim() === "" ||
    (chosen === "recommend" && t.recommendChecks.length < RECOMMEND_CHECKS.length);

  return (
    <div className="flex flex-col gap-5">
      {!editable && (
        <p className="rounded-md bg-[#EEEFFD] px-3 py-2 text-xs text-[#6265EE]">
          La décision de fin de test est prise par le super champion.
        </p>
      )}

      <div className={READING}>
        <p className="mb-2 text-sm text-slate-700">
          Du {longDate(t.start)} au{" "}
          {editable && !closed ? (
            <Input
              type="date"
              className="inline-flex h-7 w-auto"
              value={t.end}
              onChange={(event) => edit({ end: event.target.value })}
            />
          ) : (
            longDate(t.end)
          )}
          {closed && " · terminé"}
        </p>
        {progress && <TestProgressBar progress={progress} adjusted={t.adjusted} />}
        <p className="mt-1.5 text-xs text-slate-500">
          Repère {level} : {level ? LEVEL_TEST[level].label : "·"} · ajustement{" "}
          {t.adjusted ? "déjà utilisé" : "disponible (un seul)"}
          {outOfRange && <span className="text-amber-700"> · durée hors repère</span>}
        </p>
      </div>

      <section>
        <SheetSectionTitle>Critères écrits avant le test</SheetSectionTitle>
        <ul className="flex flex-col gap-1.5 pt-2">
          {CRITERIA.map(([question, threshold], index) => (
            <li key={question}>
              <label className="flex cursor-pointer items-start gap-2 text-sm">
                <input
                  type="checkbox"
                  className="mt-1 cursor-pointer accent-[#2533EC]"
                  disabled={!editable || closed}
                  checked={t.criteriaMet.includes(index)}
                  onChange={() => edit({ criteriaMet: toggle(t.criteriaMet, index) })}
                />
                <span>
                  <span className="font-medium text-slate-900">{question}</span>
                  <span className="block text-xs text-slate-500">{threshold}</span>
                </span>
              </label>
            </li>
          ))}
        </ul>
        <SheetRow title="Critère propre au cas">
          <Input
            value={t.businessCriterion}
            disabled={!editable || closed}
            onChange={(event) => edit({ businessCriterion: event.target.value })}
          />
        </SheetRow>
        <p className="text-xs text-slate-500">
          Une erreur grave suffit à abandonner ou à ajuster.
        </p>
      </section>

      <section>
        <SheetSectionTitle>Décision</SheetSectionTitle>
        {closed ? (
          <p className="pt-2 text-sm text-slate-700">
            <span className="font-medium text-slate-900">
              {DECISIONS.find(([value]) => value === t.decision)?.[1]}
            </span>{" "}
            · {t.reason}
          </p>
        ) : (
          <div className="flex flex-col gap-2 pt-2">
            <div role="radiogroup" className="flex flex-wrap gap-2">
              {DECISIONS.map(([value, label]) => {
                const disabled = !editable || (value === "adjust" && t.adjusted);
                return (
                  <button
                    key={value}
                    type="button"
                    role="radio"
                    aria-checked={chosen === value}
                    disabled={disabled}
                    onClick={() => choose(value)}
                    className={`cursor-pointer rounded-md border px-3 py-1.5 text-sm transition-colors disabled:cursor-not-allowed disabled:opacity-40 ${
                      chosen === value
                        ? "border-[#2533EC] bg-[#EEEFFD] font-medium text-[#2533EC]"
                        : "border-slate-300 text-slate-700 hover:border-slate-500"
                    }`}
                  >
                    {label}
                  </button>
                );
              })}
            </div>
            {chosen === "recommend" && (
              <ul className="flex flex-col gap-1">
                {RECOMMEND_CHECKS.map((check, index) => (
                  <li key={check}>
                    <label className="flex cursor-pointer items-start gap-2 text-sm text-slate-700">
                      <input
                        type="checkbox"
                        className="mt-1 cursor-pointer accent-[#2533EC]"
                        disabled={!editable}
                        checked={t.recommendChecks.includes(index)}
                        onChange={() =>
                          edit({ recommendChecks: toggle(t.recommendChecks, index) })
                        }
                      />
                      {check}
                    </label>
                  </li>
                ))}
              </ul>
            )}
            <Textarea
              value={t.reason}
              disabled={!editable}
              placeholder="Raison (obligatoire)"
              onChange={(event) => edit({ reason: event.target.value })}
            />
            {editable && (
              <div>
                <Button
                  className={PRIMARY}
                  disabled={blocked}
                  onClick={() => chosen && usageActions.decideTest(usage.id, chosen)}
                >
                  Enregistrer la décision
                </Button>
              </div>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
