"use client";

import { SheetRow } from "@/components/atoms/SheetRow";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { usageActions } from "@/lib/use-usages";
import { API_SOURCE, isApiSource } from "@/lib/usages/connection";
import { gridCategory } from "@/lib/usages/category";
import { CHOICE } from "@/lib/usages/field";
import { MEASURE_SOURCES } from "@/lib/usages/measures";
import {
  CATEGORIES,
  type Checkpoint,
  type SecurityCategory,
  type UsageCase,
} from "@/lib/usages/model";

interface UsageCheckpointTabProps {
  usage: UsageCase;
  /** The super champion writes it; a champion reads it. */
  editable: boolean;
}

const RISKS = Object.keys(CATEGORIES) as SecurityCategory[];

/**
 * What a case needs while it is built: who answers for it, how its use is
 * counted, how risky it is, and a word for what is left. Four fields, filled
 * as they come, none asked before the case may move.
 */
export function UsageCheckpointTab({ usage, editable }: UsageCheckpointTabProps) {
  const cp = usage.checkpoint;
  const fromGrid = gridCategory(cp.answers);
  const shown = cp.override ?? fromGrid;
  const edit = (fields: Partial<Checkpoint>) =>
    usageActions.edit(usage.id, (one) => Object.assign(one.checkpoint, fields));

  return (
    <div className="flex flex-col">
      <SheetRow title="Propriétaire">
        <Input
          value={usage.owner}
          disabled={!editable}
          placeholder="Qui s'en occupe une fois en place"
          onChange={(event) =>
            usageActions.edit(usage.id, (one) => {
              one.owner = event.target.value;
            })
          }
        />
      </SheetRow>
      <SheetRow title="Mesure de l'usage">
        <div className="flex flex-col gap-1.5">
          <select
            className={CHOICE}
            disabled={!editable}
            value={isApiSource(cp.measureSource) ? API_SOURCE : cp.measureSource}
            onChange={(event) => edit({ measureSource: event.target.value })}
          >
            <option value="">Choisir</option>
            {MEASURE_SOURCES.map((source) => (
              <option key={source}>{source}</option>
            ))}
          </select>
          {isApiSource(cp.measureSource) && (
            <button
              type="button"
              onClick={() => usageActions.setTab("connection")}
              className="cursor-pointer text-left text-sm text-[#2533EC] hover:underline"
            >
              Brancher l&apos;automatisation, dans « Branchement »
            </button>
          )}
        </div>
      </SheetRow>
      <SheetRow title="Catégorie de risque">
        <div className="flex flex-col gap-1.5">
          <div
            role="radiogroup"
            aria-label="Catégorie de risque"
            className="flex gap-1.5"
          >
            {RISKS.map((category) => (
              <button
                key={category}
                type="button"
                role="radio"
                aria-checked={shown === category}
                disabled={!editable}
                title={CATEGORIES[category]}
                onClick={() =>
                  edit({
                    override:
                      category === fromGrid || category === cp.override
                        ? null
                        : category,
                  })
                }
                className={`w-9 cursor-pointer rounded-md border py-1 text-sm font-semibold disabled:cursor-default ${
                  shown === category
                    ? "border-[#2533EC] bg-[#EEEFFD] text-[#2533EC]"
                    : "border-slate-300 text-slate-600 hover:border-slate-500"
                }`}
              >
                {category}
              </button>
            ))}
          </div>
          <p className="text-xs text-slate-500">
            {shown && `${shown} : ${CATEGORIES[shown]}. `}
            {cp.override
              ? `Corrigée à la main${fromGrid ? `, la grille donne ${fromGrid}` : ""}.`
              : fromGrid
                ? "Donnée par la grille S1.1, dans « Qualification »."
                : "La grille S1.1 se remplit dans « Qualification »."}
          </p>
        </div>
      </SheetRow>
      <SheetRow title="Notes">
        <Textarea
          value={cp.notes}
          disabled={!editable}
          placeholder="Ce qui reste à faire, ce qui bloque"
          onChange={(event) => edit({ notes: event.target.value })}
        />
      </SheetRow>
    </div>
  );
}
