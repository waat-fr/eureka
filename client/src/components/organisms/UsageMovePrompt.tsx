"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { usageActions } from "@/lib/use-usages";
import { CHOICE, PRIMARY } from "@/lib/usages/field";
import {
  EXIT_STATUSES,
  STATUSES,
  type UsageCase,
  type UsageStatus,
} from "@/lib/usages/model";

interface UsageMovePromptProps {
  usage: UsageCase;
  candidates: UsageCase[];
}

/**
 * A card dropped on the exits: which of the three ways out it takes. Every
 * other drop moves the card at once; this one only has a choice to make.
 */
export function UsageMovePrompt({ usage, candidates }: UsageMovePromptProps) {
  const [reason, setReason] = useState("");
  const [exit, setExit] = useState<UsageStatus | null>(null);
  const [target, setTarget] = useState(candidates[0]?.id ?? "");
  const blocked = !exit || (exit === "merged" && !target);

  return (
    <div className="mb-4 flex flex-col gap-2 rounded-lg border-[1.5px] border-[#2533EC] bg-[#F7F7FF] px-4 py-3">
      <h3 className="text-sm font-semibold text-[#2533EC]">Sortir ce cas du tableau</h3>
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
      <Textarea
        value={reason}
        placeholder="Un mot sur la raison (facultatif)"
        onChange={(event) => setReason(event.target.value)}
      />
      <div className="flex gap-2">
        <Button
          className={PRIMARY}
          disabled={blocked}
          onClick={() =>
            exit &&
            usageActions.confirmMove(
              usage.id,
              exit,
              reason,
              exit === "merged" ? target : undefined,
            )
          }
        >
          Confirmer
        </Button>
        <Button
          variant="ghost"
          className="cursor-pointer"
          onClick={usageActions.cancelMove}
        >
          Annuler
        </Button>
      </div>
      {exit === "merged" && (
        <p className="text-xs text-slate-500">
          La personne à l&apos;origine est ajoutée comme intéressée sur le cas
          d&apos;origine.
        </p>
      )}
    </div>
  );
}
