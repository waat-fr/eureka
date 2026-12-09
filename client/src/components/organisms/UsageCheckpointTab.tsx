"use client";

import { SecurityCategoryMark } from "@/components/atoms/SecurityCategoryMark";
import { SheetRow } from "@/components/atoms/SheetRow";
import { SheetSectionTitle } from "@/components/atoms/SheetSectionTitle";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { usageActions } from "@/lib/use-usages";
import { isComplete, securityCategory } from "@/lib/usages/category";
import { API_SOURCE, isApiSource } from "@/lib/usages/connection";
import { CHOICE, READING } from "@/lib/usages/field";
import {
  CHECKPOINT_POINTS,
  MEASURES,
  MEASURE_SOURCES,
  SECURITY_QUESTIONS,
} from "@/lib/usages/measures";
import {
  CATEGORIES,
  LEVEL_TEST,
  type Checkpoint,
  type SecurityCategory,
  type UsageCase,
} from "@/lib/usages/model";

interface UsageCheckpointTabProps {
  usage: UsageCase;
  /** The super champion writes it; a champion reads it. */
  canOverride: boolean;
}

const toggle = (list: number[], index: number) =>
  list.includes(index) ? list.filter((one) => one !== index) : [...list, index];

/**
 * The checkpoint (U1.3): five points, the six questions of S1.1, the category
 * they compute — the highest situation wins — and the measures it asks for.
 */
export function UsageCheckpointTab({ usage, canOverride }: UsageCheckpointTabProps) {
  const cp = usage.checkpoint;
  const level = usage.level ?? usage.qualification.level;
  const edit = (fields: Partial<Checkpoint>) =>
    usageActions.edit(usage.id, (one) => Object.assign(one.checkpoint, fields));
  const complete = isComplete(cp.answers);
  const reading = complete ? securityCategory(cp.answers) : null;
  const category: SecurityCategory | null = cp.override ?? reading?.category ?? null;

  return (
    <fieldset disabled={!canOverride} className="flex min-w-0 flex-col gap-5">
      {!canOverride && (
        <p className="rounded-md bg-[#EEEFFD] px-3 py-2 text-xs text-[#6265EE]">
          Le point de passage se prépare avec le super champion, qui le valide. Vous le
          lisez ici.
        </p>
      )}

      <div className="grid grid-cols-2 gap-3">
        <div className={READING}>
          <p className="text-xs text-slate-500">
            Niveau {level ?? "à fixer"} · test {level ? LEVEL_TEST[level].label : "·"}
          </p>
          <p className="mt-1 flex justify-between text-sm">
            <span className="text-slate-600">Points traités</span>
            <span className="font-semibold tabular-nums text-slate-900">
              {cp.points.length} / 5
            </span>
          </p>
          <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-white">
            <div
              className="h-full rounded-full bg-[#2533EC]"
              style={{ width: `${(cp.points.length / 5) * 100}%` }}
            />
          </div>
        </div>
        <div className="flex items-center gap-3 rounded-lg border-[1.5px] border-[#2533EC] px-3 py-2.5">
          {category ? (
            <>
              <SecurityCategoryMark category={category} large />
              <div>
                <p className="text-sm font-medium text-slate-900">
                  {CATEGORIES[category]}
                </p>
                <p className="text-xs text-slate-500">
                  {cp.override
                    ? `Modifiée : ${cp.overrideReason}`
                    : reading?.because.join(" ; ")}
                </p>
              </div>
            </>
          ) : (
            <p className="text-sm text-slate-500">
              Répondez aux 6 questions pour calculer la catégorie.
            </p>
          )}
        </div>
      </div>

      <section>
        <SheetSectionTitle>Les 5 points</SheetSectionTitle>
        {CHECKPOINT_POINTS.map((point, index) => (
          <SheetRow key={point} title={`${index + 1}. ${point}`}>
            <div className="flex flex-col gap-1.5">
              <label className="flex cursor-pointer items-center gap-2 text-xs text-slate-500">
                <input
                  type="checkbox"
                  className="cursor-pointer accent-[#2533EC]"
                  checked={cp.points.includes(index)}
                  onChange={() => edit({ points: toggle(cp.points, index) })}
                />
                Traité
              </label>
              {index === 0 && (
                <select
                  className={CHOICE}
                  value={isApiSource(cp.measureSource) ? API_SOURCE : cp.measureSource}
                  onChange={(event) => edit({ measureSource: event.target.value })}
                >
                  <option value="">Source de mesure</option>
                  {MEASURE_SOURCES.map((source) => (
                    <option key={source}>{source}</option>
                  ))}
                </select>
              )}
              {index === 0 && isApiSource(cp.measureSource) && (
                <button
                  type="button"
                  onClick={() => usageActions.setTab("connection")}
                  className="cursor-pointer text-left text-sm text-[#2533EC] hover:underline"
                >
                  Brancher l&apos;automatisation, dans « Branchement »
                </button>
              )}
              {index === 1 && (
                <button
                  type="button"
                  onClick={() => usageActions.setTab("test")}
                  className="cursor-pointer text-left text-sm text-[#2533EC] hover:underline"
                >
                  Écrit avant le test, dans « Test et décision »
                </button>
              )}
              {index === 2 && level === "N2" && (
                <p className="text-xs text-slate-500">
                  Journal d&apos;exécution obligatoire en N2.
                </p>
              )}
              {index === 3 && (
                <p className="text-xs text-slate-500">Les 6 questions ci-dessous.</p>
              )}
              {index === 4 && (
                <Input
                  value={cp.owner}
                  placeholder="Qui maintient et répond aux questions"
                  onChange={(event) => edit({ owner: event.target.value })}
                />
              )}
            </div>
          </SheetRow>
        ))}
      </section>

      <section>
        <SheetSectionTitle>Sécurisation : 6 questions (S1.1)</SheetSectionTitle>
        {SECURITY_QUESTIONS.map(({ key, label, options }) => (
          <SheetRow key={key} title={label}>
            <select
              className={`${CHOICE} w-full`}
              value={cp.answers[key] ?? ""}
              onChange={(event) =>
                edit({
                  answers: { ...cp.answers, [key]: event.target.value || undefined },
                })
              }
            >
              <option value="">Choisir</option>
              {options.map(([value, text]) => (
                <option key={value} value={value}>
                  {text}
                </option>
              ))}
            </select>
          </SheetRow>
        ))}
        {complete && canOverride && (
          <SheetRow title="Modifier la catégorie">
            <div className="flex flex-col gap-1.5">
              <select
                className={CHOICE}
                value={cp.override ?? ""}
                onChange={(event) =>
                  edit({
                    override: (event.target.value || null) as SecurityCategory | null,
                  })
                }
              >
                <option value="">Calculée</option>
                {(Object.keys(CATEGORIES) as SecurityCategory[]).map((one) => (
                  <option key={one}>{one}</option>
                ))}
              </select>
              {cp.override && (
                <Textarea
                  value={cp.overrideReason}
                  placeholder="Raison (obligatoire)"
                  onChange={(event) => edit({ overrideReason: event.target.value })}
                />
              )}
            </div>
          </SheetRow>
        )}
      </section>

      {category && (
        <section>
          <SheetSectionTitle>Mesures de la catégorie {category}</SheetSectionTitle>
          <ul className="flex flex-col gap-1.5 pt-2">
            {MEASURES.map((measure, index) => {
              const text = measure[category];
              if (!text) return null;
              return (
                <li key={measure.name}>
                  <label className="flex cursor-pointer items-start gap-2 text-sm">
                    <input
                      type="checkbox"
                      className="mt-1 cursor-pointer accent-[#2533EC]"
                      checked={cp.measures.includes(index)}
                      onChange={() => edit({ measures: toggle(cp.measures, index) })}
                    />
                    <span>
                      <span className="font-medium text-slate-900">{measure.name}</span>
                      <span className="block text-xs text-slate-500">{text}</span>
                    </span>
                  </label>
                </li>
              );
            })}
          </ul>
        </section>
      )}
    </fieldset>
  );
}
