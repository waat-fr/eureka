"use client";

import { SheetRow } from "@/components/atoms/SheetRow";
import { StructuredDescription } from "@/components/atoms/StructuredDescription";
import { SheetSectionTitle } from "@/components/atoms/SheetSectionTitle";
import { longDate } from "@/lib/usages/dates";
import { READING } from "@/lib/usages/field";
import { hours } from "@/lib/usages/gain";
import { poleOf, type UsageCase } from "@/lib/usages/model";
import {
  DURATIONS,
  FREQUENCIES,
  WHO,
  answerOf,
  hoursFromEntry,
} from "@/lib/usages/qualification";

const SENSITIVE = { yes: "oui", no: "non", unknown: "je ne sais pas" };

const Value = ({ text }: { text: string | number | undefined | null }) =>
  text === undefined || text === null || text === "" ? (
    <span className="text-slate-400">Non renseigné</span>
  ) : (
    <span className="text-slate-800">{text}</span>
  );

/** The sheet the champion filled in, read back as it was given. */
export function UsageEntryTab({ usage }: { usage: UsageCase }) {
  const { entry } = usage;
  const estimate = hoursFromEntry(entry);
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
        <SheetSectionTitle>Partie commune</SheetSectionTitle>
        <SheetRow title="À l'origine">
          <Value text={`${poleOf(usage.pole).label} · ${entry.origin}`} />
        </SheetRow>
        <div className="py-1.5">
          <p className="pb-1.5 text-sm text-slate-500">
            {usage.kind === "need" ? "Description du besoin" : "Description du cas"}
          </p>
          <StructuredDescription text={entry.description} />
        </div>
        <SheetRow title="Fréquence">
          <Value text={answerOf(FREQUENCIES, entry.frequency)} />
        </SheetRow>
        <SheetRow title="Temps sans IA">
          <Value text={answerOf(DURATIONS, entry.duration)} />
        </SheetRow>
        <SheetRow title="Qui fait la tâche">
          <Value text={answerOf(WHO, entry.who)} />
        </SheetRow>
        <SheetRow title="Outils, documents">
          <Value text={entry.tools.join(", ")} />
        </SheetRow>
        <SheetRow title="Données sensibles">
          <Value text={SENSITIVE[entry.sensitiveData]} />
        </SheetRow>
      </section>

      <section>
        <SheetSectionTitle>
          {usage.kind === "need" ? "Besoin" : "Cas mis en place"}
        </SheetSectionTitle>
        {usage.kind === "need" ? (
          <SheetRow title="Aujourd'hui">
            <Value text={entry.today} />
          </SheetRow>
        ) : (
          <>
            <SheetRow title="Avec quoi">
              <Value text={entry.builtWith} />
            </SheetRow>
            <SheetRow title="Personnes qui l'utilisent">
              <Value text={entry.users} />
            </SheetRow>
            <SheetRow title="Temps avec, relecture comprise">
              <Value text={answerOf(DURATIONS, entry.durationWith)} />
            </SheetRow>
            <SheetRow title="Servirait à d'autres">
              <Value text={entry.reusable} />
            </SheetRow>
          </>
        )}
      </section>
    </div>
  );
}
