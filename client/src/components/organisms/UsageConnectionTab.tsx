"use client";

import { useState } from "react";

import { CopyableCode } from "@/components/atoms/CopyableCode";
import { CopyableSecret } from "@/components/atoms/CopyableSecret";
import { SheetSectionTitle } from "@/components/atoms/SheetSectionTitle";
import { MintedApiKeyPanel } from "@/components/molecules/MintedApiKeyPanel";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { STATES, isUsable } from "@/lib/api-keys";
import { useUsageKeys } from "@/lib/use-usage-keys";
import {
  executionsUrl,
  isApiSource,
  powershellCall,
  pythonCall,
} from "@/lib/usages/connection";
import { longDate, monthOf } from "@/lib/usages/dates";
import { CHOICE, PRIMARY, READING } from "@/lib/usages/field";
import type { UsageCase } from "@/lib/usages/model";

interface UsageConnectionTabProps {
  usage: UsageCase;
  today: string;
  /** Minting and revoking keys is the super champion's. */
  editable: boolean;
}

/**
 * « Branchement »: how the automation behind a case reports its runs. The
 * address to call, the call ready to paste, the key that automation calls
 * with — bound to this case, and to one target when the case has several —
 * and what has come in, so one sees the wiring works.
 */
export function UsageConnectionTab({
  usage,
  today,
  editable,
}: UsageConnectionTabProps) {
  const keys = useUsageKeys(usage.id, editable);
  const targets = usage.targets.map((target) => target.name);
  const [name, setName] = useState("");
  const [target, setTarget] = useState<string>(targets.length === 1 ? targets[0] : "");
  const thisMonth = usage.executionsByMonth[monthOf(today)] ?? 0;
  const exampleTarget = targets.length > 1 ? target || targets[0] : null;

  return (
    <div className="flex flex-col gap-5">
      {!isApiSource(usage.checkpoint.measureSource) && (
        <p className="rounded-md bg-[#EEEFFD] px-3 py-2 text-xs text-[#6265EE]">
          La source de mesure de ce cas n&apos;est pas le journal d&apos;exécution.
          Choisissez « Journal d&apos;exécution (API) » au point de passage si une
          automatisation doit remonter ses exécutions.
        </p>
      )}

      <div className="grid grid-cols-2 gap-3">
        <div className={READING}>
          <p className="text-xs text-slate-500">Exécutions reçues ce mois-ci</p>
          <p className="text-xl font-semibold tabular-nums text-slate-900">
            {thisMonth}
          </p>
          <p className="text-xs text-slate-500">
            {usage.lastExecutionOn
              ? `Dernière le ${longDate(usage.lastExecutionOn)}`
              : "Aucune exécution reçue pour l'instant"}
          </p>
        </div>
        <div className="flex min-w-0 flex-col gap-1 rounded-lg border border-slate-200 px-3 py-2.5">
          <p className="text-xs text-slate-500">Code du cas</p>
          <CopyableSecret value={usage.id} />
        </div>
      </div>

      <section className="flex flex-col gap-2">
        <SheetSectionTitle>L&apos;appel à faire</SheetSectionTitle>
        <p className="text-sm text-slate-600">
          À chaque exécution, ou une fois par jour avec le total dans <code>count</code>
          , l&apos;automatisation appelle :
        </p>
        <CopyableSecret value={`POST ${executionsUrl(usage.id)}`} />
        <CopyableCode
          label="PowerShell"
          code={powershellCall(usage.id, exampleTarget)}
        />
        <CopyableCode label="Python" code={pythonCall(usage.id, exampleTarget)} />
        <p className="text-xs text-slate-500">
          Facultatifs : <code>count</code> (1 par défaut), <code>occurred_on</code> (la
          date, aujourd&apos;hui par défaut). Une clé rattachée à une cible n&apos;a pas
          besoin de <code>target_name</code>. Le même geste existe par le MCP :{" "}
          <code>record_execution(&quot;{usage.id}&quot;)</code>.
        </p>
      </section>

      {editable && (
        <section className="flex flex-col gap-2">
          <SheetSectionTitle>Les clés de ce cas</SheetSectionTitle>
          <p className="text-sm text-slate-600">
            Une clé par automatisation. Elle ne peut remonter des exécutions que pour ce
            cas
            {targets.length > 1 ? ", et pour la cible choisie" : ""}.
          </p>
          <div className="flex flex-wrap items-center gap-2">
            <Input
              aria-label="Nom de l'automatisation"
              className="min-w-48 flex-1"
              placeholder="Nom de l'automatisation, par ex. « Script relevé Sellsy »"
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
            {targets.length > 1 && (
              <select
                className={CHOICE}
                aria-label="Cible"
                value={target}
                onChange={(event) => setTarget(event.target.value)}
              >
                <option value="">Toutes les cibles</option>
                {targets.map((one) => (
                  <option key={one} value={one}>
                    {one}
                  </option>
                ))}
              </select>
            )}
            <Button
              className={PRIMARY}
              disabled={name.trim() === ""}
              onClick={async () => {
                await keys.mint(name.trim(), target || null);
                setName("");
              }}
            >
              Créer la clé
            </Button>
          </div>
          {keys.error && <p className="text-sm text-red-700">{keys.error}</p>}

          {keys.isLoading && <p className="text-sm text-slate-500">Chargement…</p>}
          {!keys.isLoading && keys.keys.length === 0 && (
            <p className="text-sm text-slate-500">Aucune clé pour ce cas.</p>
          )}
          <ul className="flex flex-col">
            {keys.keys.map((key) => (
              <li
                key={key.id}
                className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-slate-100 py-2 text-sm last:border-0"
              >
                <span
                  aria-hidden
                  className={`size-2.5 shrink-0 rounded-full ${STATES[key.state].dot}`}
                />
                <span className="min-w-0 flex-1">
                  <span className="font-medium text-slate-900">{key.name}</span>
                  <span className="text-slate-500">
                    {" "}
                    · {key.masked}
                    {key.target_name ? ` · ${key.target_name}` : ""} ·{" "}
                    {STATES[key.state].label.toLowerCase()}
                  </span>
                  <span className="block text-xs text-slate-500">
                    {key.last_used_at
                      ? `Utilisée le ${longDate(key.last_used_at.slice(0, 10))}`
                      : "Jamais utilisée"}
                  </span>
                </span>
                {isUsable(key) && (
                  <Button
                    variant="outline"
                    size="sm"
                    className="cursor-pointer"
                    onClick={() => void keys.revoke(key.id)}
                  >
                    Révoquer
                  </Button>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}

      <MintedApiKeyPanel minted={keys.minted} onClose={keys.dismissMinted} />
    </div>
  );
}
