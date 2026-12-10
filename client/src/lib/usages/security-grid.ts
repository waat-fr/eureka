import type { SecurityAnswers } from "@/lib/usages/model";

type Question = {
  [Key in keyof SecurityAnswers]-?: {
    key: Key;
    label: string;
    /** Marks a gate: a closed one holds the case in D until it is lifted. */
    gate?: true;
    options: readonly (readonly [NonNullable<SecurityAnswers[Key]>, string])[];
  };
}[keyof SecurityAnswers];

/**
 * The securing grid (S1.1 v1), worded as the grid words it: two gates, then
 * four questions, each answer listed from the least exposed to the most.
 */
export const GRID: readonly Question[] = [
  {
    key: "dataAllowed",
    label: "Les données sont-elles autorisées dans l'outil ?",
    gate: true,
    options: [
      ["yes", "oui"],
      ["no", "non"],
    ],
  },
  {
    key: "person",
    label: "L'usage évalue-t-il ou trie-t-il une personne ?",
    gate: true,
    options: [
      ["no", "non"],
      ["yes", "oui"],
    ],
  },
  {
    key: "destination",
    label: "Où va le résultat ?",
    options: [
      ["user", "reste chez moi"],
      ["team", "utilisé dans l'équipe"],
      ["system", "écrit dans un outil de référence (HubSpot, Sellsy, NetSuite…)"],
      ["client", "part chez un client ou un tiers"],
      ["commitment", "engage WAAT (prix, montant, délai)"],
    ],
  },
  {
    key: "review",
    label: "Une personne relit-elle chaque résultat avant qu'il ait un effet ?",
    options: [
      ["always", "oui, à chaque fois"],
      ["sample", "par échantillon"],
      ["never", "non"],
    ],
  },
  {
    key: "volume",
    label: "Combien de résultats par passage ?",
    options: [
      ["few", "un ou quelques-uns"],
      ["many", "des dizaines et plus"],
    ],
  },
  {
    key: "externalContent",
    label:
      "Lit-il du contenu extérieur (mails, documents clients, web) et peut-il écrire ou envoyer ?",
    options: [
      ["no", "non"],
      ["yes", "oui"],
    ],
  },
];
