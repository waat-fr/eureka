"use client";

import { X } from "lucide-react";
import { useState } from "react";

import { SheetRow } from "@/components/atoms/SheetRow";
import { SheetSectionTitle } from "@/components/atoms/SheetSectionTitle";
import { SidePanel } from "@/components/atoms/SidePanel";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useCurrentUser, useTeammates } from "@/lib/api/queries";
import { usageActions } from "@/lib/use-usages";
import { longDate } from "@/lib/usages/dates";
import { CHOICE, PRIMARY } from "@/lib/usages/field";
import { POLES, type EntrySheet, type Pole, type UsageKind } from "@/lib/usages/model";
import { DURATIONS, FREQUENCIES, WHO } from "@/lib/usages/qualification";

interface NewUsagePanelProps {
  isSuper: boolean;
  today: string;
}

const TOOLS = [
  "HubSpot",
  "Sellsy",
  "NetSuite",
  "Sitetracker",
  "Zendesk",
  "Excel",
  "mails",
  "photos",
  "PDF",
  "autre",
];
const BUILT_WITH = [
  "prompt",
  "projet Claude",
  "skill",
  "script ou petit outil",
  "fonction IA d'un logiciel",
  "autre",
];
const REUSABLE = ["oui", "avec adaptation", "non", "je ne sais pas"];

/**
 * The entry sheet of U1.1, in two branches: a need, or a case already in
 * place. Only champions and the super champion deposit; the depositor, the
 * pole and the date are filled in.
 */
export function NewUsagePanel({ isSuper, today }: NewUsagePanelProps) {
  const [kind, setKind] = useState<UsageKind>("need");
  const [pole, setPole] = useState<Pole>("tertiary");
  const [championId, setChampionId] = useState<number | null>(null);
  const { user } = useCurrentUser();
  const { teammates } = useTeammates(false, isSuper);
  const champions = teammates.filter((one) => one.role === "TEAMMATE");
  const [entry, setEntry] = useState<Partial<EntrySheet>>({ tools: [] });
  const set = (fields: Partial<EntrySheet>) => setEntry({ ...entry, ...fields });
  const complete =
    !!entry.description?.trim() &&
    entry.frequency !== undefined &&
    entry.duration !== undefined &&
    entry.who !== undefined &&
    entry.sensitiveData !== undefined;

  const choices = (
    values: string[],
    current: number | undefined,
    pick: (index: number) => void,
    name: string,
  ) => (
    <div role="radiogroup" aria-label={name} className="flex flex-wrap gap-1.5">
      {values.map((label, index) => (
        <button
          key={label}
          type="button"
          role="radio"
          aria-checked={current === index}
          onClick={() => pick(index)}
          className={`cursor-pointer rounded-md border px-2.5 py-1 text-sm ${
            current === index
              ? "border-[#2533EC] bg-[#EEEFFD] text-[#2533EC]"
              : "border-slate-300 text-slate-700 hover:border-slate-500"
          }`}
        >
          {label}
        </button>
      ))}
    </div>
  );

  return (
    <SidePanel label="Nouvelle fiche" onClose={usageActions.close}>
      <header className="border-b border-slate-200 px-5 py-4">
        <div className="flex items-start gap-2">
          <div className="flex-1">
            <h2 className="text-lg font-semibold text-slate-900">Nouvelle fiche</h2>
            <p className="text-sm text-slate-500">
              Un besoin de votre équipe, ou un cas d&apos;usage déjà mis en place.
              Décrivez le problème, pas la solution.
            </p>
          </div>
          <button
            type="button"
            aria-label="Fermer"
            onClick={usageActions.close}
            className="cursor-pointer rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="size-4" aria-hidden />
          </button>
        </div>
        <dl className="mt-3 grid grid-cols-3 gap-4 text-sm">
          <div>
            <dt className="text-xs text-slate-500">Déposant</dt>
            <dd className="font-medium text-slate-900">{user?.display_name ?? "·"}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate-500">Date</dt>
            <dd className="font-medium text-slate-900">{longDate(today)}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate-500">Pôle</dt>
            <dd className="font-medium text-slate-900">
              <select
                className={CHOICE}
                value={pole}
                onChange={(event) => setPole(event.target.value as Pole)}
              >
                {POLES.map(({ value, label }) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </dd>
          </div>
        </dl>
        {isSuper && (
          <label className="mt-2 flex items-center gap-2 text-xs text-slate-500">
            Pour le compte de
            <select
              className={CHOICE}
              value={championId ?? ""}
              onChange={(event) =>
                setChampionId(
                  event.target.value === "" ? null : Number(event.target.value),
                )
              }
            >
              <option value="">moi-même</option>
              {champions.map((one) => (
                <option key={one.id} value={one.id}>
                  {one.display_name}
                </option>
              ))}
            </select>
          </label>
        )}
      </header>

      <form
        className="min-h-0 flex-1 overflow-y-auto px-5 py-4"
        onSubmit={(event) => {
          event.preventDefault();
          if (complete)
            void usageActions.create({
              kind,
              pole,
              entry: entry as EntrySheet,
              championId,
            });
        }}
      >
        <section>
          <SheetSectionTitle>Partie commune</SheetSectionTitle>
          <SheetRow title="1. Vous remontez">
            {choices(
              ["un besoin", "un cas d'usage mis en place"],
              kind === "need" ? 0 : 1,
              (index) => setKind(index === 0 ? "need" : "in_place"),
              "Type de fiche",
            )}
          </SheetRow>
          <SheetRow title="2. Personne à l'origine">
            <Input
              placeholder="Son rôle"
              value={entry.origin ?? ""}
              onChange={(event) => set({ origin: event.target.value })}
            />
          </SheetRow>
          <SheetRow
            title={
              kind === "need" ? "3. Le problème à résoudre" : "3. Ce que fait le cas"
            }
          >
            <Textarea
              value={entry.description ?? ""}
              onChange={(event) => set({ description: event.target.value })}
            />
          </SheetRow>
          <SheetRow title="4. Fréquence">
            {choices(
              FREQUENCIES,
              entry.frequency,
              (frequency) => set({ frequency }),
              "Fréquence",
            )}
          </SheetRow>
          <SheetRow title="5. Temps sans IA">
            {choices(
              DURATIONS,
              entry.duration,
              (duration) => set({ duration }),
              "Temps",
            )}
          </SheetRow>
          <SheetRow title="6. Qui fait la tâche">
            {choices(WHO, entry.who, (who) => set({ who }), "Qui")}
          </SheetRow>
          <SheetRow title="7. Outils, documents">
            <div className="flex flex-wrap gap-x-3 gap-y-1">
              {TOOLS.map((tool) => (
                <label
                  key={tool}
                  className="flex cursor-pointer items-center gap-1.5 text-sm text-slate-700"
                >
                  <input
                    type="checkbox"
                    className="cursor-pointer accent-[#2533EC]"
                    checked={entry.tools?.includes(tool) ?? false}
                    onChange={(event) =>
                      set({
                        tools: event.target.checked
                          ? [...(entry.tools ?? []), tool]
                          : (entry.tools ?? []).filter((one) => one !== tool),
                      })
                    }
                  />
                  {tool}
                </label>
              ))}
            </div>
          </SheetRow>
          <SheetRow title="8. Données sensibles">
            {choices(
              ["oui", "non", "je ne sais pas"],
              entry.sensitiveData === undefined
                ? undefined
                : ["yes", "no", "unknown"].indexOf(entry.sensitiveData),
              (index) =>
                set({ sensitiveData: (["yes", "no", "unknown"] as const)[index] }),
              "Données clients, personnelles ou financières",
            )}
          </SheetRow>
        </section>

        <section className="mt-5">
          <SheetSectionTitle>
            {kind === "need" ? "Si c'est un besoin" : "Si c'est un cas mis en place"}
          </SheetSectionTitle>
          {kind === "need" ? (
            <SheetRow title="9. Aujourd'hui">
              <Textarea
                placeholder="Comment fait-on, qu'a-t-on déjà essayé"
                value={entry.today ?? ""}
                onChange={(event) => set({ today: event.target.value })}
              />
            </SheetRow>
          ) : (
            <>
              <SheetRow title="9. Avec quoi">
                {choices(
                  BUILT_WITH,
                  entry.builtWith ? BUILT_WITH.indexOf(entry.builtWith) : undefined,
                  (index) => set({ builtWith: BUILT_WITH[index] }),
                  "Avec quoi",
                )}
              </SheetRow>
              <SheetRow title="10. Personnes qui l'utilisent">
                <Input
                  type="number"
                  className="w-24"
                  value={entry.users ?? ""}
                  onChange={(event) => set({ users: Number(event.target.value) })}
                />
              </SheetRow>
              <SheetRow title="11. Temps avec, relecture comprise">
                {choices(
                  DURATIONS,
                  entry.durationWith,
                  (durationWith) => set({ durationWith }),
                  "Temps avec",
                )}
              </SheetRow>
              <SheetRow title="12. Servirait à d'autres">
                {choices(
                  REUSABLE,
                  entry.reusable ? REUSABLE.indexOf(entry.reusable) : undefined,
                  (index) => set({ reusable: REUSABLE[index] }),
                  "Réutilisable",
                )}
              </SheetRow>
            </>
          )}
        </section>

        <div className="mt-5 flex items-center gap-3">
          <Button type="submit" className={PRIMARY} disabled={!complete}>
            Déposer la fiche
          </Button>
          <span className="text-xs text-slate-500">
            Arrive en « {kind === "need" ? "Besoin" : "Signalé"} » ; le super champion
            est prévenu.
          </span>
        </div>
      </form>
    </SidePanel>
  );
}
