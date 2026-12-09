"use client";

import { SecurityCategoryMark } from "@/components/atoms/SecurityCategoryMark";
import { SheetRow } from "@/components/atoms/SheetRow";
import { SheetSectionTitle } from "@/components/atoms/SheetSectionTitle";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { usageActions } from "@/lib/use-usages";
import { securityCategory } from "@/lib/usages/category";
import { CHOICE, PRIMARY, READING } from "@/lib/usages/field";
import { hours } from "@/lib/usages/gain";
import {
  LEVELS,
  type Level,
  type Qualification,
  type UsageCase,
} from "@/lib/usages/model";
import {
  EFFORTS,
  QUADRANTS,
  TRACKING_THRESHOLD,
  VALUE_CLASSES,
  hoursFromEntry,
  quadrant,
  valueClass,
  type ValueClass,
} from "@/lib/usages/qualification";

interface UsageQualificationTabProps {
  usage: UsageCase;
  editable: boolean;
}

const PRESUMED = [
  {
    key: "destination",
    label: "Où va le résultat ?",
    options: [
      ["user", "reste chez l'utilisateur"],
      ["internal", "utilisé en interne"],
      ["system", "écrit dans un système de référence"],
      ["client", "envoyé à un client ou un tiers"],
    ],
  },
  {
    key: "data",
    label: "Quelles données ?",
    options: [
      ["green", "vert"],
      ["orange", "orange"],
      ["red", "rouge"],
    ],
  },
  {
    key: "commitment",
    label: "Engagement ou personne ?",
    options: [
      ["none", "non"],
      ["commitment", "un prix, un montant, un délai"],
      ["person", "une appréciation sur une personne"],
    ],
  },
] as const;

const NEED_DECISIONS = [
  ["go", "On y va"],
  ["waiting", "En attente"],
  ["no", "Non"],
  ["merged", "Fusionné"],
] as const;

const IN_PLACE_DECISIONS = [
  ["adoption_only", "Compté en adoption seulement"],
  ["tracked", "Suivi dans le registre"],
  ["tracked_and_shared", "Suivi et candidat au partage"],
] as const;

/**
 * Qualifying a case (U1.2): light for a case already in place, six steps for
 * a need. Reserved to the super champion; a champion reads the outcome.
 */
export function UsageQualificationTab({ usage, editable }: UsageQualificationTabProps) {
  const q = usage.qualification;
  const edit = (fields: Partial<Qualification>) =>
    usageActions.edit(usage.id, (one) => Object.assign(one.qualification, fields));
  const ready = !!(q.needDecision ?? q.inPlaceDecision) && q.reason.trim() !== "";

  const lock = !editable && (
    <p className="mb-3 rounded-md bg-[#EEEFFD] px-3 py-2 text-xs text-[#6265EE]">
      Réservé au super champion. Vous voyez le résultat.
    </p>
  );

  const decision = (
    <>
      <SheetRow title="Raison">
        <Textarea
          value={q.reason}
          disabled={!editable}
          onChange={(event) => edit({ reason: event.target.value })}
          placeholder="Pourquoi, y compris quand c'est non"
        />
      </SheetRow>
      {editable && (
        <div className="pt-3">
          <Button
            className={PRIMARY}
            disabled={!ready}
            onClick={() => usageActions.saveQualification(usage.id)}
          >
            Enregistrer la qualification
          </Button>
        </div>
      )}
    </>
  );

  if (usage.kind === "in_place") {
    const gain = q.hoursAtStake;
    return (
      <div className="flex flex-col gap-4">
        {lock}
        <p className="text-sm text-slate-500">
          Cas mis en place en autonomie : qualification légère.
        </p>
        <div className={READING}>
          <p className="text-sm text-slate-800">
            {gain === null
              ? "Gain à estimer."
              : gain < TRACKING_THRESHOLD
                ? "Sous le seuil de suivi : compté en adoption, pas suivi en valeur."
                : "Au-dessus du seuil de 2 h/mois : suivi en valeur dans le registre."}
          </p>
        </div>
        <section>
          <SheetSectionTitle>Quatre étapes</SheetSectionTitle>
          <SheetRow title="1. Porte risque">
            <select
              className={CHOICE}
              disabled={!editable}
              value={q.risk ?? ""}
              onChange={(event) =>
                edit({ risk: (event.target.value || null) as Qualification["risk"] })
              }
            >
              <option value="">Choisir</option>
              <option value="no">Non</option>
              <option value="yes">Oui : revue S1 avant toute diffusion</option>
            </select>
          </SheetRow>
          <SheetRow title="2. Gain estimé">
            <span className="flex items-center gap-2 text-sm">
              <Input
                type="number"
                className="w-24"
                disabled={!editable}
                value={gain ?? ""}
                onChange={(event) =>
                  edit({
                    hoursAtStake:
                      event.target.value === "" ? null : Number(event.target.value),
                  })
                }
              />
              h/mois, déclaré et décoté
            </span>
          </SheetRow>
          <SheetRow title="3. Réutilisable ailleurs">
            <select
              className={CHOICE}
              disabled={!editable}
              value={q.reusable ?? ""}
              onChange={(event) => edit({ reusable: event.target.value || null })}
            >
              <option value="">Choisir</option>
              {["oui", "avec adaptation", "non", "je ne sais pas"].map((value) => (
                <option key={value}>{value}</option>
              ))}
            </select>
          </SheetRow>
          <SheetRow title="4. Décision">
            <select
              className={CHOICE}
              disabled={!editable}
              value={q.inPlaceDecision ?? ""}
              onChange={(event) =>
                edit({
                  inPlaceDecision: (event.target.value ||
                    null) as Qualification["inPlaceDecision"],
                })
              }
            >
              <option value="">Choisir</option>
              {IN_PLACE_DECISIONS.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </SheetRow>
          <SheetRow title="Niveau">
            <LevelChoice
              value={q.level}
              disabled={!editable}
              onChange={(level) => edit({ level })}
            />
          </SheetRow>
          {decision}
        </section>
      </div>
    );
  }

  const presumedComplete = !!(
    q.presumed.destination &&
    q.presumed.data &&
    q.presumed.commitment
  );
  const presumed = presumedComplete ? securityCategory(q.presumed, true) : null;
  const value = valueClass(q.hoursAtStake);
  const fromEntry = hoursFromEntry(usage.entry);
  const reading = quadrant(q.hoursAtStake, q.effort, q.maturity);

  return (
    <div className="flex flex-col gap-4">
      {lock}
      <div className="grid grid-cols-[1.4fr_1fr] gap-3">
        <QuadrantGrid value={value} effort={q.effort} />
        <div className={READING}>
          <p className="text-xs text-slate-500">Lecture valeur × effort</p>
          <p className="font-medium text-slate-900">
            {reading ?? "Renseigner la valeur et l'effort"}
          </p>
          {q.qualityStake && (
            <p className="text-xs text-slate-500">Enjeu qualité ou client noté</p>
          )}
          {presumed && (
            <p className="mt-2 flex items-center gap-1.5 text-xs text-slate-600">
              Catégorie pressentie <SecurityCategoryMark category={presumed.category} />
              {presumed.category === "D" && (
                <span className="font-medium text-red-700">à signaler</span>
              )}
            </p>
          )}
        </div>
      </div>

      <section>
        <SheetSectionTitle>Six étapes</SheetSectionTitle>
        <SheetRow title="1. Porte risque">
          <div className="flex flex-col gap-1.5">
            {PRESUMED.map(({ key, label, options }) => (
              <label
                key={key}
                className="flex items-center justify-between gap-2 text-sm text-slate-600"
              >
                {label}
                <select
                  className={CHOICE}
                  disabled={!editable}
                  value={q.presumed[key] ?? ""}
                  onChange={(event) =>
                    edit({
                      presumed: {
                        ...q.presumed,
                        [key]: event.target.value || undefined,
                      },
                    })
                  }
                >
                  <option value="">Choisir</option>
                  {options.map(([option, text]) => (
                    <option key={option} value={option}>
                      {text}
                    </option>
                  ))}
                </select>
              </label>
            ))}
          </div>
        </SheetRow>
        <SheetRow title={"2. Existe-t-il déjà ?"}>
          <select
            className={CHOICE}
            disabled={!editable}
            value={q.exists ?? ""}
            onChange={(event) =>
              edit({ exists: (event.target.value || null) as Qualification["exists"] })
            }
          >
            <option value="">Choisir</option>
            <option value="no">Non</option>
            <option value="yes">Oui : orienter vers l&apos;existant</option>
          </select>
        </SheetRow>
        <SheetRow title="3. Valeur">
          <span className="flex items-center gap-2 text-sm text-slate-600">
            <Input
              type="number"
              className="w-24"
              disabled={!editable}
              value={q.hoursAtStake ?? ""}
              onChange={(event) =>
                edit({
                  hoursAtStake:
                    event.target.value === "" ? null : Number(event.target.value),
                })
              }
            />
            h/mois
            {fromEntry !== null && <> · fiche : {hours(fromEntry)} h</>}
            {value && <span className="text-slate-500">· {VALUE_CLASSES[value]}</span>}
          </span>
        </SheetRow>
        <SheetRow title="4. Effort">
          <select
            className={CHOICE}
            disabled={!editable}
            value={q.effort ?? ""}
            onChange={(event) =>
              edit({ effort: (event.target.value || null) as Qualification["effort"] })
            }
          >
            <option value="">Choisir</option>
            <option value="low">Faible (prompt, skill simple)</option>
            <option value="medium">Moyen (petit outil)</option>
            <option value="high">Fort (développement)</option>
          </select>
        </SheetRow>
        <SheetRow title="5. Maturité">
          <select
            className={CHOICE}
            disabled={!editable}
            value={q.maturity ?? ""}
            onChange={(event) =>
              edit({
                maturity: (event.target.value || null) as Qualification["maturity"],
              })
            }
          >
            <option value="">Choisir</option>
            <option value="ready">Prêt</option>
            <option value="unclear">À clarifier</option>
            <option value="not_ready">Pas prêt</option>
          </select>
        </SheetRow>
        <SheetRow title="Enjeu qualité ou client">
          <label className="flex cursor-pointer items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              className="cursor-pointer accent-[#2533EC]"
              disabled={!editable}
              checked={q.qualityStake}
              onChange={(event) => edit({ qualityStake: event.target.checked })}
            />
            Peut monter d&apos;un cran
          </label>
        </SheetRow>
        <SheetRow title="6. Décision">
          <div className="flex flex-wrap gap-2">
            <select
              className={CHOICE}
              disabled={!editable}
              value={q.needDecision ?? ""}
              onChange={(event) =>
                edit({
                  needDecision: (event.target.value ||
                    null) as Qualification["needDecision"],
                })
              }
            >
              <option value="">Choisir</option>
              {NEED_DECISIONS.map(([option, text]) => (
                <option key={option} value={option}>
                  {text}
                </option>
              ))}
            </select>
            {q.needDecision === "go" && (
              <LevelChoice
                value={q.level}
                disabled={!editable}
                onChange={(level) => edit({ level })}
              />
            )}
          </div>
        </SheetRow>
        {decision}
      </section>
    </div>
  );
}

function LevelChoice({
  value,
  disabled,
  onChange,
}: {
  value: Level | null;
  disabled: boolean;
  onChange: (level: Level | null) => void;
}) {
  return (
    <select
      className={CHOICE}
      disabled={disabled}
      value={value ?? ""}
      onChange={(event) => onChange((event.target.value || null) as Level | null)}
    >
      <option value="">Niveau</option>
      {LEVELS.map((level) => (
        <option key={level}>{level}</option>
      ))}
    </select>
  );
}

function QuadrantGrid({
  value,
  effort,
}: {
  value: ValueClass | null;
  effort: string | null;
}) {
  const rows: ValueClass[] = ["high", "moderate", "below"];
  return (
    <div className="grid grid-cols-[auto_repeat(3,1fr)] gap-0.5 text-center text-[11px]">
      <span />
      {Object.values(EFFORTS).map((label) => (
        <span key={label} className="py-1 font-medium text-slate-500">
          {label}
        </span>
      ))}
      {rows.map((row) => [
        <span
          key={row}
          className="pr-1.5 text-right font-medium text-slate-500 self-center"
        >
          {row === "below" ? "< 2 h" : VALUE_CLASSES[row]}
        </span>,
        ...(["low", "medium", "high"] as const).map((column) => (
          <span
            key={`${row}-${column}`}
            className={`rounded border px-1 py-1.5 leading-tight ${
              value === row && effort === column
                ? "border-[#2533EC] bg-[#2533EC] font-medium text-white"
                : "border-slate-200 text-slate-600"
            }`}
          >
            {QUADRANTS[row][column]}
          </span>
        )),
      ])}
    </div>
  );
}
