/**
 * The AI use cases the champions bring up, and what the super champion keeps
 * of them.
 *
 * A mock-up: nothing here comes from the API yet. The shapes follow the data
 * dictionary of the programme (one case, several targets) so that the day the
 * module gets a server, the screens keep their props and only the hook moves.
 */

export type UsageStatus =
  | "need"
  | "reported"
  | "qualifying"
  | "in_development"
  | "testing"
  | "kept"
  | "recommended"
  | "project"
  | "abandoned"
  | "merged"
  | "withdrawn";

export type Pole =
  | "operations"
  | "support"
  | "customer_service"
  | "tertiary"
  | "co_ownership"
  | "landlords";

export type Level = "N0" | "N1" | "N2" | "N3";
export type SecurityCategory = "A" | "B" | "C" | "D";
export type Confidence = "measured" | "estimated" | "declared";
export type Period = "day" | "week" | "month";
export type UsageKind = "need" | "in_place";
export type Role = "champion" | "super_champion";

/** The six questions of the securing matrix, answered at the checkpoint. */
export interface SecurityAnswers {
  destination?: "user" | "internal" | "system" | "client";
  review?: "always" | "sample" | "never";
  correction?: "easy" | "effort" | "impossible";
  volume?: "one" | "tens" | "hundreds";
  data?: "green" | "orange" | "red";
  commitment?: "none" | "commitment" | "person";
}

export interface Target {
  name: string;
  people: number;
  frequency: number;
  period: Period;
  perPerson: boolean;
  minutesBefore: number;
  minutesAfter: number;
  completionRate: number;
  confidence: Confidence;
  expectedFrequency: number;
  expectedMinutesSaved: number;
  /** This month's count when it is read automatically, else null. */
  counter: number | null;
}

/** The entry sheet a champion fills in (two branches). */
export interface EntrySheet {
  origin: string;
  description: string;
  /** The three ranges: an index into their scale, null while unanswered. */
  frequency: number | null;
  duration: number | null;
  who: number | null;
  tools: string[];
  sensitiveData: "yes" | "no" | "unknown";
  today?: string;
  builtWith?: string;
  users?: number;
  durationWith?: number;
  reusable?: string;
}

export type Effort = "low" | "medium" | "high";
export type Maturity = "ready" | "unclear" | "not_ready";
export type NeedDecision = "go" | "waiting" | "no" | "merged";
export type InPlaceDecision = "adoption_only" | "tracked" | "tracked_and_shared";

export interface Qualification {
  risk: "yes" | "no" | null;
  presumed: Pick<SecurityAnswers, "destination" | "data" | "commitment">;
  exists: "yes" | "no" | null;
  hoursAtStake: number | null;
  effort: Effort | null;
  maturity: Maturity | null;
  qualityStake: boolean;
  level: Level | null;
  needDecision: NeedDecision | null;
  inPlaceDecision: InPlaceDecision | null;
  reusable: string | null;
  reason: string;
}

export interface Checkpoint {
  answers: SecurityAnswers;
  override: SecurityCategory | null;
  overrideReason: string;
  measures: number[];
  points: number[];
  measureSource: string;
  owner: string;
}

export type TestDecision = "keep" | "recommend" | "adjust" | "abandon";

export interface TestRun {
  start: string | null;
  end: string | null;
  businessCriterion: string;
  criteriaMet: number[];
  decision: TestDecision | null;
  reason: string;
  adjusted: boolean;
  recommendChecks: number[];
}

export interface HistoryLine {
  date: string;
  status: UsageStatus;
  by: string;
  reason: string;
}

export interface UsageCase {
  /** The public code, « CU-2026-003 »: what every screen and every route names it by. */
  id: string;
  name: string;
  kind: UsageKind;
  pole: Pole;
  /** Who the sheet belongs to, read as a role (« Champion Tertiaire »). */
  champion: string;
  championId: number | null;
  owner: string;
  createdOn: string;
  status: UsageStatus;
  level: Level | null;
  /** Hours spent building, testing and maintaining the case, all months together. */
  timeSpentHours: number;
  timeSpentByMonth: Record<string, number>;
  /** Runs reported by the case's execution log, « YYYY-MM » → count. */
  executionsByMonth: Record<string, number>;
  /** The day of the latest run reported, if any. */
  lastExecutionOn: string | null;
  entry: EntrySheet;
  qualification: Qualification;
  checkpoint: Checkpoint;
  test: TestRun;
  targets: Target[];
  nextReview: string | null;
  interested: number;
  history: HistoryLine[];
  mergedInto?: string;
}

/** Where a case leaves the board: folded, never a column of its own. */
export const EXIT_STATUSES: readonly UsageStatus[] = [
  "abandoned",
  "merged",
  "withdrawn",
];

/** Every status, in the order a case travels them. */
export const STATUSES: Record<UsageStatus, { label: string; dot: string }> = {
  need: { label: "Besoin", dot: "bg-slate-400" },
  reported: { label: "Signalé", dot: "bg-slate-400" },
  qualifying: { label: "En qualification", dot: "bg-[#6265EE]" },
  in_development: { label: "En développement", dot: "bg-[#2533EC]" },
  testing: { label: "En test", dot: "bg-amber-500" },
  kept: { label: "Gardé", dot: "bg-[#2BE9A3]" },
  recommended: { label: "Recommandé", dot: "bg-emerald-600" },
  project: { label: "Passé en projet", dot: "bg-[#2533EC]" },
  abandoned: { label: "Abandonné", dot: "bg-red-600" },
  merged: { label: "Fusionné", dot: "bg-slate-300" },
  withdrawn: { label: "Retiré", dot: "bg-slate-500" },
};

export const POLES: readonly { value: Pole; label: string; bullet: string }[] = [
  { value: "operations", label: "Opérations", bullet: "bg-[#2533EC]" },
  { value: "support", label: "Support", bullet: "bg-[#6265EE]" },
  { value: "customer_service", label: "Service client", bullet: "bg-[#2BE9A3]" },
  { value: "tertiary", label: "Tertiaire", bullet: "bg-amber-500" },
  { value: "co_ownership", label: "Copropriété", bullet: "bg-rose-500" },
  { value: "landlords", label: "Bailleurs", bullet: "bg-slate-500" },
];

export const poleOf = (value: Pole) => POLES.find((pole) => pole.value === value)!;

export const LEVELS: readonly Level[] = ["N0", "N1", "N2", "N3"];

export const LEVEL_TEST: Record<
  Level,
  { label: string; days: [number, number] | null }
> = {
  N0: { label: "pas de test formel", days: null },
  N1: { label: "4 à 6 semaines", days: [28, 42] },
  N2: { label: "6 à 8 semaines", days: [42, 56] },
  N3: { label: "fixée par le comité", days: null },
};

export const CATEGORIES: Record<SecurityCategory, string> = {
  A: "Assistance relue",
  B: "Usage encadré",
  C: "Écriture dans un système ou en volume",
  D: "Sans filet",
};

export const CONFIDENCE: Record<Confidence, { label: string; weight: number }> = {
  measured: { label: "mesuré", weight: 1 },
  estimated: { label: "estimé", weight: 0.75 },
  declared: { label: "déclaré", weight: 0.5 },
};
