import type { SecurityAnswers, SecurityCategory, UsageCase } from "@/lib/usages/model";
import { GRID } from "@/lib/usages/security-grid";

export interface CategoryReading {
  category: SecurityCategory;
  /** What put the case in that category, in the reader's words. */
  because: string[];
}

export const isComplete = (answers: SecurityAnswers) =>
  GRID.every((question) => answers[question.key] !== undefined);

/**
 * The category of the securing grid (S1.1 v1): the most exposed situation
 * fixes it. Each line below is a line of the grid's table, read top down.
 */
export function securityCategory(answers: SecurityAnswers): CategoryReading {
  const { destination, review, volume, externalContent } = answers;
  const reviewed = review === "always";
  const unreviewed = review !== undefined && !reviewed;
  const found: { category: SecurityCategory; reason: string }[] = [];
  const at = (category: SecurityCategory, reason: string) =>
    found.push({ category, reason });

  if (answers.dataAllowed === "no") at("D", "Données non autorisées dans l'outil");
  if (answers.person === "yes") at("D", "Évalue ou trie une personne");
  if ((destination === "client" || destination === "commitment") && unreviewed)
    at("D", "Part chez un client, ou engage WAAT, sans relecture de chaque résultat");
  if (externalContent === "yes" && unreviewed)
    at("D", "Lit du contenu extérieur et peut agir, sans relecture de chaque résultat");

  if (destination === "system") at("C", "Écrit dans un outil de référence");
  if (externalContent === "yes" && reviewed)
    at("C", "Lit du contenu extérieur et peut agir, relu à chaque fois");
  if (volume === "many" && unreviewed)
    at("C", "Des dizaines de résultats et plus, sans relecture de chaque résultat");

  if (destination === "client" && reviewed)
    at("B", "Part chez un client, relu à chaque fois");
  if (destination === "commitment" && reviewed)
    at("B", "Engage WAAT, relu à chaque fois");
  if ((destination === "user" || destination === "team") && unreviewed)
    at("B", "Reste chez moi ou dans l'équipe, sans relecture de chaque résultat");
  if (volume === "many" && reviewed)
    at("B", "Des dizaines de résultats et plus, relus à chaque fois");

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
 * The category the grid gives: none while it is half answered, except that a
 * closed gate reads D at once, nothing the other answers say bringing it lower.
 */
export function gridCategory(answers: SecurityAnswers): SecurityCategory | null {
  if (answers.dataAllowed === "no" || answers.person === "yes") return "D";
  return isComplete(answers) ? securityCategory(answers).category : null;
}

/** The category a case carries: the super champion's correction first, then the grid's. */
export const caseCategory = (one: UsageCase): SecurityCategory | null =>
  one.checkpoint.override ?? gridCategory(one.checkpoint.answers);
