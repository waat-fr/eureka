import type { Effort, EntrySheet, Maturity } from "@/lib/usages/model";

export type ValueClass = "below" | "moderate" | "high";

/** Hours a month for the whole target under which a case is counted, not tracked. */
export const TRACKING_THRESHOLD = 2;

export function valueClass(hoursAtStake: number | null): ValueClass | null {
  if (hoursAtStake === null) return null;
  if (hoursAtStake < TRACKING_THRESHOLD) return "below";
  return hoursAtStake <= 20 ? "moderate" : "high";
}

export const VALUE_CLASSES: Record<ValueClass, string> = {
  high: "Forte",
  moderate: "Modérée",
  below: "Sous le seuil",
};

export const EFFORTS: Record<Effort, string> = {
  low: "Faible",
  medium: "Moyen",
  high: "Fort",
};

/** The value × effort grid of U1.2, read as words rather than a score. */
export const QUADRANTS: Record<ValueClass, Record<Effort, string>> = {
  high: { low: "Priorité", medium: "À planifier", high: "Dossier N3 pour le comité" },
  moderate: {
    low: "À faire (souvent N0 ou N1)",
    medium: "Si la capacité le permet",
    high: "Non, sauf enjeu qualité ou client",
  },
  below: { low: "N0 si c'est immédiat, sinon non", medium: "Non", high: "Non" },
};

/** Where a need lands: a data or process not ready puts it on hold whatever the grid says. */
export function quadrant(
  hoursAtStake: number | null,
  effort: Effort | null,
  maturity: Maturity | null,
): string | null {
  if (maturity === "not_ready") return "En attente : donnée ou process pas prêt";
  const value = valueClass(hoursAtStake);
  if (!value || !effort) return null;
  return QUADRANTS[value][effort];
}

export const FREQUENCIES = [
  "plusieurs fois par jour",
  "chaque jour",
  "chaque semaine",
  "chaque mois",
  "plus rarement",
];
export const DURATIONS = ["moins de 5 min", "5 à 15 min", "15 min à 1 h", "plus d'1 h"];
export const WHO = ["une personne", "l'équipe", "plusieurs équipes", "je ne sais pas"];

const USES_A_MONTH = [63, 21, 4.33, 1, 0.5];
const MINUTES = [3, 10, 30, 75];
const PEOPLE = [1, 6, 15, 1];

/** The answer a sheet gave on one scale, or null when it gave none. */
export const answerOf = (scale: string[], index: number | null | undefined) =>
  index === null || index === undefined ? null : (scale[index] ?? null);

/**
 * An order of magnitude read off the ranges of the entry sheet, before any
 * interview. Null while one range is unanswered: nothing is guessed in its place.
 */
export function hoursFromEntry({
  frequency,
  duration,
  who,
}: EntrySheet): number | null {
  if (frequency === null || duration === null || who === null) return null;
  return (USES_A_MONTH[frequency] * MINUTES[duration] * PEOPLE[who]) / 60;
}
