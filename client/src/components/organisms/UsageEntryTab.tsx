"use client";

import { useState } from "react";

import { SheetRow } from "@/components/atoms/SheetRow";
import { StructuredDescription } from "@/components/atoms/StructuredDescription";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { usageActions } from "@/lib/use-usages";
import { longDate } from "@/lib/usages/dates";
import { CHOICE, READING } from "@/lib/usages/field";
import { hours } from "@/lib/usages/gain";
import type { EntrySheet, UsageCase } from "@/lib/usages/model";
import {
  DURATIONS,
  FREQUENCIES,
  WHO,
  answerOf,
  hoursFromEntry,
} from "@/lib/usages/qualification";

const SENSITIVE = { yes: "oui", no: "non", unknown: "je ne sais pas" };

interface UsageEntryTabProps {
  usage: UsageCase;
  /** The super champion corrects the sheet; a champion reads it back. */
  editable?: boolean;
}

/** The sheet the champion filled in: one list of answers, corrected in place. */
export function UsageEntryTab({ usage, editable = false }: UsageEntryTabProps) {
  const { entry } = usage;
  const estimate = hoursFromEntry(entry);
  const [writing, setWriting] = useState(false);
  const set = (fields: Partial<EntrySheet>) =>
    usageActions.edit(usage.id, (one) => Object.assign(one.entry, fields));

  const text = (key: keyof EntrySheet, placeholder = "") =>
    editable ? (
      <Input
        value={(entry[key] as string | undefined) ?? ""}
        placeholder={placeholder}
        onChange={(event) => set({ [key]: event.target.value })}
      />
    ) : (
      <Value text={entry[key] as string | undefined} />
    );

  const range = (
    key: "frequency" | "duration" | "who" | "durationWith",
    scale: string[],
  ) =>
    editable ? (
      <select
        className={CHOICE}
        value={entry[key] ?? ""}
        onChange={(event) =>
          set({ [key]: event.target.value === "" ? null : Number(event.target.value) })
        }
      >
        <option value="">Non renseigné</option>
        {scale.map((answer, index) => (
          <option key={answer} value={index}>
            {answer}
          </option>
        ))}
      </select>
    ) : (
      <Value text={answerOf(scale, entry[key])} />
    );

  return (
    <div className="flex flex-col gap-5">
      <div className="grid grid-cols-2 gap-3">
        <div className={READING}>
          <p className="text-xs text-slate-500">
            Heures en jeu, estimées depuis la fiche
          </p>
          {estimate === null ? (
            <>
              <p className="text-xl font-semibold text-slate-400">Non estimées</p>
              <p className="text-xs text-slate-500">
                La fiche ne dit pas encore la fréquence, la durée et qui fait la tâche
              </p>
            </>
          ) : (
            <>
              <p className="text-xl font-semibold tabular-nums text-slate-900">
                {hours(estimate)} h/mois
              </p>
              <p className="text-xs text-slate-500">
                Ordre de grandeur pour la qualification
              </p>
            </>
          )}
        </div>
        <div className="rounded-lg border border-slate-200 px-3 py-2.5 text-xs text-slate-600">
          <p>
            Déposé le {longDate(usage.createdOn)} par {usage.history[0]?.by}
          </p>
          <p>Champion référent : {usage.champion}</p>
          <p>
            {usage.interested} intéressé{usage.interested > 1 ? "s" : ""} rattaché
            {usage.interested > 1 ? "s" : ""}
          </p>
        </div>
      </div>

      <section>
        <div className="py-1.5">
          <div className="flex items-center justify-between pb-1.5">
            <p className="text-sm text-slate-500">
              {usage.kind === "need" ? "Description du besoin" : "Description du cas"}
            </p>
            {editable && (
              <button
                type="button"
                onClick={() => setWriting(!writing)}
                className="cursor-pointer text-sm text-[#2533EC] hover:underline"
              >
                {writing ? "Terminé" : "Modifier"}
              </button>
            )}
          </div>
          {writing ? (
            <Textarea
              rows={10}
              aria-label="Description"
              value={entry.description}
              onChange={(event) => set({ description: event.target.value })}
            />
          ) : (
            <StructuredDescription text={entry.description} />
          )}
        </div>
        <SheetRow title="À l'origine">{text("origin", "Qui l'a remonté")}</SheetRow>
        {usage.kind === "need" ? (
          <SheetRow title="Aujourd'hui">
            {text("today", "Comment on fait sans IA")}
          </SheetRow>
        ) : (
          <>
            <SheetRow title="Avec quoi">{text("builtWith")}</SheetRow>
            <SheetRow title="Personnes qui l'utilisent">
              {editable ? (
                <Input
                  type="number"
                  className="w-24"
                  value={entry.users ?? ""}
                  onChange={(event) =>
                    set({
                      users:
                        event.target.value === ""
                          ? undefined
                          : Number(event.target.value),
                    })
                  }
                />
              ) : (
                <Value text={entry.users} />
              )}
            </SheetRow>
          </>
        )}
        <SheetRow title="Fréquence">{range("frequency", FREQUENCIES)}</SheetRow>
        <SheetRow title="Temps sans IA">{range("duration", DURATIONS)}</SheetRow>
        {usage.kind === "in_place" && (
          <SheetRow title="Temps avec, relecture comprise">
            {range("durationWith", DURATIONS)}
          </SheetRow>
        )}
        <SheetRow title="Qui fait la tâche">{range("who", WHO)}</SheetRow>
        <SheetRow title="Outils, documents">
          {editable ? (
            <Input
              value={entry.tools.join(", ")}
              placeholder="Séparés par des virgules"
              onChange={(event) =>
                set({
                  tools: event.target.value
                    .split(",")
                    .map((tool) => tool.trim())
                    .filter(Boolean),
                })
              }
            />
          ) : (
            <Value text={entry.tools.join(", ")} />
          )}
        </SheetRow>
        <SheetRow title="Données sensibles">
          {editable ? (
            <select
              className={CHOICE}
              value={entry.sensitiveData}
              onChange={(event) =>
                set({
                  sensitiveData: event.target.value as EntrySheet["sensitiveData"],
                })
              }
            >
              {Object.entries(SENSITIVE).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          ) : (
            <Value text={SENSITIVE[entry.sensitiveData]} />
          )}
        </SheetRow>
        {usage.kind === "in_place" && (
          <SheetRow title="Servirait à d'autres">{text("reusable")}</SheetRow>
        )}
      </section>
    </div>
  );
}

function Value({ text }: { text: string | number | undefined | null }) {
  return text === undefined || text === null || text === "" ? (
    <span className="text-slate-400">Non renseigné</span>
  ) : (
    <span className="text-slate-800">{text}</span>
  );
}
