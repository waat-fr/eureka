import type { SecurityAnswers, SecurityCategory, UsageCase } from "@/lib/usages/model";

export interface CategoryReading {
  category: SecurityCategory;
  /** What put the case in that category, in the reader's words. */
  because: string[];
}

const QUESTIONS = [
  "destination",
  "review",
  "correction",
  "volume",
  "data",
  "commitment",
] as const;

export const isComplete = (answers: SecurityAnswers) =>
  QUESTIONS.every((question) => answers[question] !== undefined);

/**
 * The category of the securing matrix (S1.1): the highest situation wins.
 *
 * `presumed` reads the three questions the qualification asks (where the
 * result goes, which data, which commitment) and assumes each result is read
 * before it acts — the checkpoint confirms it or not.
 */
export function securityCategory(
  answers: SecurityAnswers,
  presumed = false,
): CategoryReading {
  const review = presumed ? "always" : answers.review;
  const reviewed = review === "always";
  const found: { category: SecurityCategory; reason: string }[] = [];
  const at = (category: SecurityCategory, reason: string) =>
    found.push({ category, reason });

  if (answers.commitment === "person") at("D", "Appréciation sur une personne");
  if (answers.correction === "impossible") at("D", "Effet irréversible");
  if (answers.destination === "client" && review && !reviewed)
    at("D", "Envoyé à un client sans relecture unitaire");
  if (answers.commitment === "commitment" && review && !reviewed)
    at("D", "Engagement sans relecture unitaire");

  if (answers.destination === "system") at("C", "Écrit dans un système de référence");
  if (answers.volume === "hundreds") at("C", "Centaines de résultats par passage");
  if (answers.correction === "effort") at("C", "Correction difficile");
  if (answers.data === "red") at("C", "Données rouges");

  if (answers.destination === "client")
    at("B", "Destiné à un client, relu à chaque fois");
  if (answers.commitment === "commitment") at("B", "Engagement relu à chaque fois");
  if (
    review &&
    !reviewed &&
    (answers.destination === "user" || answers.destination === "internal")
  )
    at("B", "Interne, sans relecture unitaire");
  if (answers.volume === "tens") at("B", "Quelques dizaines de résultats par passage");

  const category = found.reduce<SecurityCategory>(
    (highest, one) => (one.category > highest ? one.category : highest),
    "A",
  );
  return {
    category,
    because: found.filter((one) => one.category === category).map((one) => one.reason),
  };
}

/**
 * The category a case carries: the checkpoint's once its six questions are
 * answered (or the super champion's override), the presumed one before.
 */
export function caseCategory(one: UsageCase): SecurityCategory | null {
  const { answers, override } = one.checkpoint;
  if (override) return override;
  if (isComplete(answers)) return securityCategory(answers).category;
  const { presumed } = one.qualification;
  if (presumed.destination && presumed.data && presumed.commitment)
    return securityCategory(presumed, true).category;
  return null;
}
