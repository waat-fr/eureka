import type { SecurityAnswers } from "@/lib/usages/model";

/** The six questions of S1.1, as the checkpoint asks them. */
export const SECURITY_QUESTIONS: {
  key: keyof SecurityAnswers;
  label: string;
  options: [string, string][];
}[] = [
  {
    key: "destination",
    label: "Où va le résultat ?",
    options: [
      ["user", "reste chez l'utilisateur"],
      ["internal", "utilisé en interne"],
      ["system", "écrit dans un système de référence"],
      ["client", "envoyé ou visible par un client ou un tiers"],
    ],
  },
  {
    key: "review",
    label: "Une personne relit-elle chaque résultat ?",
    options: [
      ["always", "oui, à chaque fois"],
      ["sample", "par échantillon"],
      ["never", "non"],
    ],
  },
  {
    key: "correction",
    label: "S'il est faux, peut-on corriger facilement ?",
    options: [
      ["easy", "oui (brouillon, document interne)"],
      ["effort", "avec effort"],
      ["impossible", "non (envoyé, payé, engagé)"],
    ],
  },
  {
    key: "volume",
    label: "Combien de résultats par passage ?",
    options: [
      ["one", "un"],
      ["tens", "quelques dizaines"],
      ["hundreds", "centaines et plus"],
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
    label: "Touche-t-il un engagement ou une personne ?",
    options: [
      ["none", "non"],
      ["commitment", "un prix, un montant, un délai, une garantie"],
      ["person", "une appréciation sur une personne"],
    ],
  },
];

/** The measures of each category (S1.1, section 5): null where it does not apply. */
export const MEASURES: {
  name: string;
  A: string | null;
  B: string | null;
  C: string;
  D: string;
}[] = [
  {
    name: "Passage obligatoire",
    A: "Seulement s'il est partagé",
    B: "Oui",
    C: "Oui",
    D: "Oui ; signalé au comité",
  },
  {
    name: "Tests avant",
    A: "3 à 5 cas",
    B: "10 cas réels avec résultat attendu",
    C: "Jeu de référence d'environ 30 cas, seuil d'erreur écrit avant",
    D: "Idem C, seuil plus exigeant",
  },
  {
    name: "Exécution à blanc",
    A: null,
    B: "Si l'usage tourne seul",
    C: "Oui, relue par le métier",
    D: "Oui, relue par le métier",
  },
  {
    name: "Relecture de l'outil",
    A: "Une autre personne que l'auteur",
    B: "Une autre personne que l'auteur",
    C: "Idem, plus avis d'Engineering s'il touche un système",
    D: "Idem C, plus le propriétaire métier",
  },
  {
    name: "Accord du propriétaire de l'outil cible",
    A: null,
    B: null,
    C: "Oui",
    D: "Oui",
  },
  {
    name: "Droits",
    A: "Ceux de l'utilisateur",
    B: "Ceux de l'utilisateur",
    C: "Lecture seule pour tester ; écriture limitée aux champs prévus",
    D: "Idem C",
  },
  {
    name: "Mise en production",
    A: "Directe",
    B: "Test borné",
    C: "Sauvegarde avant ; 10, puis 100, puis tout ; plafond par passage ; marquage",
    D: "Idem C, plus une période probatoire relue",
  },
  {
    name: "Relecture des résultats en production",
    A: "Par l'utilisateur, toujours",
    B: "À chaque fois si client ou engagement ; sinon 5 % le 1er mois",
    C: "5 % le 1er mois, puis contrôle mensuel",
    D: "Chaque résultat pendant la période probatoire",
  },
  {
    name: "Journal d'exécution",
    A: null,
    B: "Si l'usage tourne seul",
    C: "Oui, avec les fiches modifiées",
    D: "Oui",
  },
  { name: "Documentation minimale", A: null, B: "Oui", C: "Oui", D: "Oui" },
  {
    name: "Go",
    A: "Champion",
    B: "Super champion",
    C: "Super champion, avec l'accord du propriétaire de l'outil",
    D: "Super champion et propriétaire métier ; comité informé",
  },
];

/** The five points of the checkpoint (U1.3). */
export const CHECKPOINT_POINTS = [
  "Gains et mesure de l'usage",
  "Critère de succès",
  "Remontée de la donnée",
  "Sécurisation",
  "Propriétaire",
];

/** Where a case's uses are counted from (V1). The first is the one an automation reports to. */
export const MEASURE_SOURCES = [
  "Journal d'exécution (API)",
  "Trace dans l'outil métier",
  "Console d'usage",
  "Estimation revue tous les 3 mois",
];

/** The four common criteria, written before the test (U1.4). */
export const CRITERIA: [string, string][] = [
  ["Est-ce utilisé ?", "Au moins la moitié de la fréquence attendue"],
  [
    "Est-ce utile ?",
    "Gain au-dessus de 2 h/mois et au moins la moitié de l'attendu ; utilisateurs gênés si on l'enlève",
  ],
  ["Est-ce fiable ?", "Aboutissement d'au moins 80 % ; aucune erreur grave"],
  ["Est-ce tenable ?", "Un propriétaire identifié ; coût inférieur au gain"],
];

/** What recommending asks for, on top of keeping (U1.4, 3.3). */
export const RECOMMEND_CHECKS = [
  "Utile à d'autres : la même tâche existe dans une autre équipe",
  "Utilisable sans son auteur : fiche usage prête, avec un exemple et les limites",
  "Sécurisation faite au niveau voulu",
  "Propriétaire d'accord pour répondre aux autres équipes",
];
