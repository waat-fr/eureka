import type {
  Checkpoint as ApiCheckpoint,
  EntrySheet as ApiEntrySheet,
  Qualification as ApiQualification,
  TestRun as ApiTestRun,
  UsageCaseResponse,
  UsageTarget as ApiTarget,
  UsageTargetResponse,
} from "@/lib/api/generated/model";
import type {
  Checkpoint,
  EntrySheet,
  Qualification,
  Target,
  TestRun,
  UsageCase,
} from "@/lib/usages/model";

/**
 * The use cases as the screens read them, from the use cases as the API
 * serves them.
 *
 * The two shapes carry the same fields — the API's are the screens' own names
 * in snake_case, each typed on both sides — so the translation is a renaming,
 * written once here, under test, rather than in every component.
 */

const toCamel = (key: string) =>
  key.replace(/_([a-z])/g, (_, letter: string) => letter.toUpperCase());
const toSnake = (key: string) =>
  key.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);

function rename(value: unknown, name: (key: string) => string): unknown {
  if (Array.isArray(value)) return value.map((one) => rename(one, name));
  if (value && typeof value === "object")
    return Object.fromEntries(
      Object.entries(value).map(([key, inner]) => [name(key), rename(inner, name)]),
    );
  return value;
}

const camel = <T>(value: unknown) => rename(value, toCamel) as T;
const snake = <T>(value: unknown) => rename(value, toSnake) as T;

/** « 2026-09-16T07:00:00Z » → « 2026-09-16 », the day as Paris reads it. */
const parisDay = (instant: string) =>
  new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Paris" }).format(
    new Date(instant),
  );

/** An answer the server fills with `null` is an answer nobody gave yet. */
const answered = <T extends object>(answers: T) =>
  Object.fromEntries(
    Object.entries(answers).filter(([, value]) => value !== null),
  ) as T;

/**
 * This month's counter: what the execution log counted, and zero — not the
 * estimate — for a case that keeps a log and logged nothing this month.
 */
function counted(target: Target, logged: boolean): Target {
  return { ...target, counter: target.counter ?? (logged ? 0 : null) };
}

export function fromApi(one: UsageCaseResponse): UsageCase {
  const qualification = camel<Qualification>(one.qualification);
  const checkpoint = camel<Checkpoint>(one.checkpoint);
  const logged = Object.keys(one.executions_by_month).length > 0;
  return {
    id: one.code,
    name: one.name,
    kind: one.kind,
    pole: one.pole,
    champion: one.champion?.display_name ?? "Sans champion",
    championId: one.champion_id,
    owner: one.owner,
    createdOn: parisDay(one.created_at),
    status: one.status,
    level: one.level,
    timeSpentHours: one.time_spent_hours,
    timeSpentByMonth: one.time_spent_by_month,
    executionsByMonth: one.executions_by_month,
    lastExecutionOn: one.last_execution_on,
    entry: camel<EntrySheet>(one.entry),
    qualification: { ...qualification, presumed: answered(qualification.presumed) },
    checkpoint: { ...checkpoint, answers: answered(checkpoint.answers) },
    test: camel<TestRun>(one.test),
    targets: one.targets.map((target: UsageTargetResponse) =>
      counted(camel<Target>(target), logged),
    ),
    nextReview: one.next_review,
    interested: one.interested,
    history: one.history.map((line) => ({
      date: parisDay(line.at),
      status: line.status,
      by: line.by?.display_name ?? "Compte supprimé",
      reason: line.reason,
    })),
    mergedInto: one.merged_into ?? undefined,
  };
}

export const entryToApi = (entry: EntrySheet) => snake<ApiEntrySheet>(entry);
export const qualificationToApi = (q: Qualification) => snake<ApiQualification>(q);
export const checkpointToApi = (c: Checkpoint) => snake<ApiCheckpoint>(c);
export const testToApi = (t: TestRun) => snake<ApiTestRun>(t);

/** A target as it is sent: the counter is read from the execution log, never written. */
export const targetToApi = (target: Target) =>
  snake<ApiTarget>(
    Object.fromEntries(Object.entries(target).filter(([key]) => key !== "counter")),
  );
