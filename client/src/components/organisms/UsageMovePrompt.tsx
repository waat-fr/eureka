"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { usageActions } from "@/lib/use-usages";
import { addDays, longDate } from "@/lib/usages/dates";
import { CHOICE, PRIMARY } from "@/lib/usages/field";
import { RECOMMEND_CHECKS } from "@/lib/usages/measures";
import {
  EXIT_STATUSES,
  LEVEL_TEST,
  STATUSES,
  type UsageCase,
  type UsageStatus,
} from "@/lib/usages/model";
import { EXIT, moveStep, type MoveTarget } from "@/lib/usages/moves";

interface UsageMovePromptProps {
  usage: UsageCase;
  to: MoveTarget;
  candidates: UsageCase[];
  today: string;
}

/**
 * What a card dropped on a column asks for, above the tab where it is
 * answered. The case moves when the step is done, never before.
 */
export function UsageMovePrompt({
  usage,
  to,
  candidates,
  today,
}: UsageMovePromptProps) {
  const step = moveStep(usage, to);
  const [reason, setReason] = useState("");
  const [exit, setExit] = useState<UsageStatus | null>(null);
  const [target, setTarget] = useState(candidates[0]?.id ?? "");
  const [checks, setChecks] = useState<number[]>([]);
  const level = usage.level ?? usage.qualification.level;
  const title =
    to === EXIT ? "Sortir ce cas du tableau" : `Passer en « ${STATUSES[to].label} »`;

  const cancel = (
    <Button
      variant="ghost"
      className="cursor-pointer"
      onClick={usageActions.cancelMove}
    >
      Annuler
    </Button>
  );
  const why = (
    <Textarea
      value={reason}
      placeholder="Raison (obligatoire)"
      onChange={(event) => setReason(event.target.value)}
    />
  );
  const confirm = (status: UsageStatus, disabled = false) => (
    <Button
      className={PRIMARY}
      disabled={disabled || reason.trim() === ""}
      onClick={() =>
        usageActions.confirmMove(
          usage.id,
          status,
          reason,
          status === "merged" ? target : undefined,
        )
      }
    >
      Confirmer
    </Button>
  );

  let body: React.ReactNode;
  switch (step.kind) {
    case "refused":
      body = (
        <>
          <p className="text-sm text-slate-600">{step.why}</p>
          <div>{cancel}</div>
        </>
      );
      break;
    case "launch_test": {
      const days = level ? LEVEL_TEST[level].days : null;
      body = step.ready ? (
        <>
          <p className="text-sm text-slate-600">
            Point de passage complet. Fin de test proposée le{" "}
            {longDate(addDays(today, days ? days[1] : 42))} (
            {level && LEVEL_TEST[level].label}).
          </p>
          <div className="flex gap-2">
            <Button
              className={PRIMARY}
              onClick={() => usageActions.launchTest(usage.id)}
            >
              Lancer le test
            </Button>
            {cancel}
          </div>
        </>
      ) : (
        <>
          <p className="text-sm text-slate-600">
            {step.missing} C&apos;est l&apos;onglet ci-dessous.
          </p>
          <div>{cancel}</div>
        </>
      );
      break;
    }
    case "end_test":
      body = (
        <>
          <p className="text-sm text-slate-600">
            Cochez les critères atteints, puis enregistrez la décision et sa raison,
            ci-dessous.
          </p>
          <div>{cancel}</div>
        </>
      );
      break;
    case "project":
      body = step.ready ? (
        <>
          <p className="text-sm text-slate-600">
            Décision du comité IA. Le suivi passe dans le board Monday
            d&apos;Engineering.
          </p>
          {why}
          <div className="flex gap-2">
            {confirm("project")}
            {cancel}
          </div>
        </>
      ) : (
        <>
          <p className="text-sm text-slate-600">
            Réservé aux cas N3 arbitrés par le comité. Fixez d&apos;abord le niveau N3
            dans la qualification.
          </p>
          <div>{cancel}</div>
        </>
      );
      break;
    case "recommend":
      body = (
        <>
          {RECOMMEND_CHECKS.map((check, index) => (
            <label
              key={check}
              className="flex cursor-pointer items-start gap-2 text-sm text-slate-700"
            >
              <input
                type="checkbox"
                className="mt-1 cursor-pointer accent-[#2533EC]"
                checked={checks.includes(index)}
                onChange={() =>
                  setChecks(
                    checks.includes(index)
                      ? checks.filter((one) => one !== index)
                      : [...checks, index],
                  )
                }
              />
              {check}
            </label>
          ))}
          {why}
          <div className="flex gap-2">
            {confirm("recommended", checks.length < RECOMMEND_CHECKS.length)}
            {cancel}
          </div>
        </>
      );
      break;
    case "exit":
      body = (
        <>
          <div role="radiogroup" className="flex flex-wrap gap-2">
            {EXIT_STATUSES.map((status) => (
              <button
                key={status}
                type="button"
                role="radio"
                aria-checked={exit === status}
                onClick={() => setExit(status)}
                className={`cursor-pointer rounded-md border px-3 py-1.5 text-sm ${
                  exit === status
                    ? "border-[#2533EC] bg-[#EEEFFD] font-medium text-[#2533EC]"
                    : "border-slate-300 text-slate-700 hover:border-slate-500"
                }`}
              >
                {STATUSES[status].label}
              </button>
            ))}
          </div>
          {exit === "merged" && (
            <label className="flex items-center gap-2 text-sm text-slate-600">
              Rattacher à
              <select
                className={`${CHOICE} min-w-0 flex-1`}
                value={target}
                onChange={(event) => setTarget(event.target.value)}
              >
                {candidates.map((one) => (
                  <option key={one.id} value={one.id}>
                    {one.id} {one.name}
                  </option>
                ))}
              </select>
            </label>
          )}
          {why}
          <div className="flex gap-2">
            {confirm(exit ?? "abandoned", !exit)}
            {cancel}
          </div>
          {exit === "merged" && (
            <p className="text-xs text-slate-500">
              La personne à l&apos;origine est ajoutée comme intéressée sur le cas
              d&apos;origine.
            </p>
          )}
        </>
      );
      break;
    default:
      body = (
        <>
          {to === "kept" && level === "N0" && (
            <p className="text-sm text-slate-600">N0 : compté sans test formel.</p>
          )}
          {why}
          <div className="flex gap-2">
            {confirm(to as UsageStatus)}
            {cancel}
          </div>
        </>
      );
  }

  return (
    <div className="mb-4 flex flex-col gap-2 rounded-lg border-[1.5px] border-[#2533EC] bg-[#F7F7FF] px-4 py-3">
      <h3 className="text-sm font-semibold text-[#2533EC]">{title}</h3>
      {body}
    </div>
  );
}
