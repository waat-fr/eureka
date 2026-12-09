import {
  ChartColumnIncreasing,
  KeyRound,
  ListChecks,
  ScrollText,
  Sparkles,
  Users,
  type LucideIcon,
} from "lucide-react";

import type { Role } from "@/lib/api/generated/model";
import { holds } from "@/lib/roles";

/**
 * The band of the bar a screen is listed under: the use cases one works on
 * every day, then what holds the tool up — who has access, what was done, and
 * the keys machines report through.
 */
export type Band = "usages" | "platform";

const BANDS: readonly { band: Band; label: string | null }[] = [
  { band: "usages", label: null },
  { band: "platform", label: "Plateforme" },
];

export interface Screen {
  href: string;
  label: string;
  Icon: LucideIcon;
  band: Band;
  /** The rung one has to stand on to see it at all. */
  seenFrom?: Role;
}

/** The screens the application is made of, in the order they are read in. */
export const SCREENS: readonly Screen[] = [
  {
    href: "/usages",
    label: "Tableau des usages",
    Icon: Sparkles,
    band: "usages",
    seenFrom: "MANAGER",
  },
  // A champion's whole tool: the sheets they filed, read in full.
  { href: "/usages/cases", label: "Cas d'usage", Icon: ListChecks, band: "usages" },
  {
    href: "/usages/figures",
    label: "Chiffres IA",
    Icon: ChartColumnIncreasing,
    band: "usages",
    seenFrom: "MANAGER",
  },

  // The platform is the super champion's: a champion has nothing to do there.
  {
    href: "/users",
    label: "Utilisateurs",
    Icon: Users,
    band: "platform",
    seenFrom: "MANAGER",
  },
  // The register read across: who did what, on which case, through which key.
  {
    href: "/logs",
    label: "Journal",
    Icon: ScrollText,
    band: "platform",
    seenFrom: "MANAGER",
  },
  // The keys skills and automations will push their execution logs with.
  {
    href: "/api-keys",
    label: "Clés d'API",
    Icon: KeyRound,
    band: "platform",
    seenFrom: "MANAGER",
  },
] as const;

/** The screens a given role is shown. */
export function screensFor(role: Role | undefined): readonly Screen[] {
  return SCREENS.filter((screen) => !screen.seenFrom || holds(role, screen.seenFrom));
}

/** One band of the bar: its heading, if it has one, and the tabs under it. */
export interface NavBand {
  band: Band;
  label: string | null;
  screens: readonly Screen[];
}

/** The bar a given role reads, banded. A band with nothing in it is not drawn. */
export function bandsFor(role: Role | undefined): readonly NavBand[] {
  const shown = screensFor(role);
  return BANDS.map(({ band, label }) => ({
    band,
    label,
    screens: shown.filter((screen) => screen.band === band),
  })).filter((band) => band.screens.length > 0);
}
