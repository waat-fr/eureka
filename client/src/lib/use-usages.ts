"use client";

import { type QueryClient, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useSyncExternalStore } from "react";

import type { UsageCaseResponse } from "@/lib/api/generated/model";
import {
  changeUsageCaseStatus,
  createUsageCase,
  declareUsageCaseTime,
  getListUsageCaseTimeQueryKey,
  getListUsageCasesQueryKey,
  replaceUsageCaseTargets,
  updateUsageCase,
  useListUsageCases,
} from "@/lib/api/generated/usages/usages";
import { mutationResult, useCurrentUser } from "@/lib/api/queries";
import { holds } from "@/lib/roles";
import {
  checkpointToApi,
  entryToApi,
  fromApi,
  qualificationToApi,
  targetToApi,
  testToApi,
} from "@/lib/usages/api-mapping";
import { caseCategory } from "@/lib/usages/category";
import { addDays, parisToday } from "@/lib/usages/dates";
import {
  LEVEL_TEST,
  type EntrySheet,
  type Level,
  type Pole,
  type SecurityCategory,
  type Target,
  type TestDecision,
  type UsageCase,
  type UsageKind,
  type UsageStatus,
} from "@/lib/usages/model";
import {
  EXIT,
  awaitsConfirmation,
  moveStep,
  type MoveTarget,
} from "@/lib/usages/moves";
import { dropOn, statusAfterQualification, type Phase } from "@/lib/usages/pipeline";

/**
 * The use cases, read from the API, and what the screens are doing with them.
 *
 * The cases come from `GET /usages`: a champion is served their own, a manager
 * every one. Around them the store keeps what only this browser knows — which
 * case is open, on which tab, the filters, the move a dropped card asks for —
 * and the drafts: a sheet edited field by field is shown at once and saved a
 * moment later, as one `PATCH`, rather than one request per keystroke.
 */

export type UsageTab =
  | "entry"
  | "qualification"
  | "checkpoint"
  | "test"
  | "targets"
  | "time"
  | "connection"
  | "history";

export interface UsageFilters {
  poles: Pole[];
  levels: Level[];
  categories: SecurityCategory[];
  owners: string[];
}

export interface PendingMove {
  to: MoveTarget;
}

interface UsagesState {
  /** A manager reading the tool as one champion sees it, by their id. */
  preview: number | null;
  openId: string | null;
  tab: UsageTab;
  move: PendingMove | null;
  creating: boolean;
  filters: UsageFilters;
  exitsOpen: boolean;
  drafts: Record<string, UsageCase>;
  /**
   * The status a case is being moved to, shown at once: the card lands in its
   * new column as it is dropped, not when the server has answered.
   */
  moving: Record<string, UsageStatus>;
  error: string | null;
}

const NO_FILTER: UsageFilters = {
  poles: [],
  levels: [],
  categories: [],
  owners: [],
};

let state: UsagesState = {
  preview: null,
  openId: null,
  tab: "entry",
  move: null,
  creating: false,
  filters: NO_FILTER,
  exitsOpen: false,
  drafts: {},
  moving: {},
  error: null,
};

const subscribers = new Set<() => void>();

function set(next: Partial<UsagesState>) {
  state = { ...state, ...next };
  subscribers.forEach((callback) => callback());
}

function subscribe(callback: () => void) {
  subscribers.add(callback);
  return () => subscribers.delete(callback);
}

const read = () => state;

/** What the server last served, so that a gesture starts from it. */
let served: UsageCase[] = [];
let client: QueryClient | null = null;

const SAVE_DELAY_MS = 700;
const pending = new Map<string, ReturnType<typeof setTimeout>>();

const current = (id: string) => state.drafts[id] ?? served.find((one) => one.id === id);

async function refresh() {
  await client?.invalidateQueries({ queryKey: getListUsageCasesQueryKey() });
}

function failed(error: unknown) {
  set({
    error:
      error instanceof Error
        ? `L'enregistrement n'a pas abouti : ${error.message}`
        : "L'enregistrement n'a pas abouti.",
  });
}

/** Sends what the draft changed, then lets the next read replace it. */
async function save(id: string) {
  pending.delete(id);
  const draft = state.drafts[id];
  const base = served.find((one) => one.id === id);
  if (!draft || !base) return;
  try {
    // Only what moved goes: every field sent is one more line in the journal.
    const moved = <K extends keyof UsageCase>(key: K) =>
      JSON.stringify(draft[key]) !== JSON.stringify(base[key]);
    const change: Parameters<typeof updateUsageCase>[1] = {};
    if (moved("name")) change.name = draft.name;
    if (moved("owner")) change.owner = draft.owner;
    if (moved("level")) change.level = draft.level;
    if (moved("qualification"))
      change.qualification = qualificationToApi(draft.qualification);
    if (moved("checkpoint")) change.checkpoint = checkpointToApi(draft.checkpoint);
    if (moved("test")) change.test = testToApi(draft.test);
    if (moved("nextReview")) change.next_review = draft.nextReview;
    if (Object.keys(change).length > 0) await updateUsageCase(id, change);
    if (moved("targets"))
      await replaceUsageCaseTargets(id, draft.targets.map(targetToApi));
    await refresh();
    const rest = { ...state.drafts };
    delete rest[id];
    set({ drafts: rest, error: null });
  } catch (error) {
    failed(error);
  }
}

/** Saves now what was waiting, before a gesture that depends on it. */
async function flush(id: string) {
  const timer = pending.get(id);
  if (timer) clearTimeout(timer);
  if (state.drafts[id]) await save(id);
}

function change(id: string, edit: (one: UsageCase) => void) {
  const base = current(id);
  if (!base) return;
  const copy = structuredClone(base);
  edit(copy);
  set({ drafts: { ...state.drafts, [id]: copy } });
  const timer = pending.get(id);
  if (timer) clearTimeout(timer);
  pending.set(
    id,
    setTimeout(() => void save(id), SAVE_DELAY_MS),
  );
}

async function moveTo(
  id: string,
  status: UsageStatus,
  reason: string,
  mergedInto?: string,
) {
  set({ moving: { ...state.moving, [id]: status } });
  try {
    await flush(id);
    await changeUsageCaseStatus(id, {
      status,
      reason,
      merged_into: mergedInto ?? null,
    });
    await refresh();
    set({ error: null });
  } catch (error) {
    failed(error);
  } finally {
    const rest = { ...state.moving };
    delete rest[id];
    set({ moving: rest });
  }
}

export interface NewSheet {
  kind: UsageKind;
  pole: Pole;
  entry: EntrySheet;
  championId: number | null;
}

export const usageActions = {
  /** Reads the tool as a champion sees it; `null` is the super champion's own view. */
  preview(championId: number | null) {
    set({
      preview: championId,
      openId: null,
      move: null,
      creating: false,
      filters: NO_FILTER,
    });
  },

  open(id: string, tab: UsageTab = "entry") {
    set({ openId: id, tab, move: null, creating: false });
  },

  close() {
    if (state.openId) void flush(state.openId);
    set({ openId: null, move: null, creating: false });
  },

  setTab(tab: UsageTab) {
    set({ tab });
  },

  setFilters(filters: Partial<UsageFilters>) {
    set({ filters: { ...state.filters, ...filters } });
  },

  clearFilters() {
    set({ filters: NO_FILTER });
  },

  toggleExits() {
    set({ exitsOpen: !state.exitsOpen });
  },

  dismissError() {
    set({ error: null });
  },

  /**
   * A move asked for: open the case on the step that decides it. A move that
   * needs nothing more is made at once, and the case opens where work goes on.
   */
  async requestMove(id: string, to: MoveTarget) {
    const one = current(id);
    if (!one || one.status === to) return;
    const tab: UsageTab =
      one.status === "testing" && ["kept", "recommended", "abandoned"].includes(to)
        ? "test"
        : to === "qualifying"
          ? "qualification"
          : to === "testing" || to === "in_development"
            ? "checkpoint"
            : "history";
    const step = moveStep(one, to);
    if (step.kind === "direct" && to !== EXIT) {
      set({ openId: id, tab, move: null, creating: false });
      return moveTo(id, to, step.reason);
    }
    set({ openId: id, tab, move: { to }, creating: false });
  },

  /** A card dropped on a phase: ask for the move that phase stands for. */
  dropOnPhase(id: string, phase: Phase | typeof EXIT) {
    const one = current(id);
    const to = one && dropOn(one, phase);
    if (to) void usageActions.requestMove(id, to);
  },

  cancelMove() {
    set({ move: null });
  },

  async launchTest(id: string) {
    const today = parisToday();
    change(id, (one) => {
      const level = (one.level ?? one.qualification.level) as Level;
      const days = LEVEL_TEST[level].days;
      one.level = level;
      one.test.start = today;
      one.test.end = addDays(today, days ? days[1] : 42);
    });
    const one = current(id);
    set({ move: null, tab: "test" });
    await moveTo(
      id,
      "testing",
      `Point de passage validé, catégorie ${one ? caseCategory(one) : ""}`,
    );
  },

  async confirmMove(id: string, to: UsageStatus, reason: string, mergeInto?: string) {
    if (to === "kept" || to === "recommended")
      change(id, (one) => {
        one.nextReview = addDays(parisToday(), 30);
      });
    set({ move: null });
    await moveTo(id, to, reason, to === "merged" ? mergeInto : undefined);
  },

  edit(id: string, edit: (one: UsageCase) => void) {
    change(id, edit);
  },

  async saveQualification(id: string) {
    change(id, (one) => {
      if (one.qualification.level) one.level = one.qualification.level;
    });
    const one = current(id);
    if (!one) return;
    const q = one.qualification;
    if (q.needDecision === "merged") {
      await flush(id);
      return set({ move: { to: EXIT }, tab: "history" });
    }
    const next = statusAfterQualification(one);
    if (next) await moveTo(id, next, q.reason);
    else await flush(id);
    if (next === "in_development") set({ tab: "checkpoint" });
  },

  async decideTest(id: string, decision: TestDecision) {
    const reason = current(id)?.test.reason ?? "";
    if (decision === "adjust") {
      change(id, (one) => {
        one.test.adjusted = true;
        one.test.end = addDays(parisToday(), 28);
        one.test.reason = "";
      });
      set({ move: null });
      return flush(id);
    }
    const status = (
      { keep: "kept", recommend: "recommended", abandon: "abandoned" } as const
    )[decision];
    change(id, (one) => {
      one.test.decision = decision;
      if (status !== "abandoned") one.nextReview = addDays(parisToday(), 30);
    });
    set({ move: null });
    await moveTo(id, status, reason);
  },

  addTarget(id: string, target: Target) {
    change(id, (one) => {
      one.targets.push(target);
    });
  },

  startCreating() {
    set({ creating: true, openId: null, move: null });
  },

  async create(sheet: NewSheet) {
    try {
      const created = mutationResult<UsageCaseResponse>(
        await createUsageCase({
          kind: sheet.kind,
          pole: sheet.pole,
          entry: entryToApi(sheet.entry),
          champion_id: sheet.championId,
        }),
      );
      await refresh();
      set({ creating: false, openId: created.code, tab: "entry", error: null });
    } catch (error) {
      failed(error);
    }
  },

  /** One's own hours on a case for a month; declaring again replaces them. */
  async declareTime(id: string, month: string, hours: number, note: string) {
    try {
      await declareUsageCaseTime(id, { month, hours, note: note.trim() || null });
      await client?.invalidateQueries({ queryKey: getListUsageCaseTimeQueryKey(id) });
      await refresh();
      set({ error: null });
    } catch (error) {
      failed(error);
    }
  },
};

export function useUsages() {
  const queryClient = useQueryClient();
  const ui = useSyncExternalStore(subscribe, read, read);
  const { user } = useCurrentUser();
  const query = useListUsageCases();
  const today = useMemo(() => parisToday(), []);

  const fromServer = useMemo(() => {
    const data = query.data?.data;
    return Array.isArray(data) ? data.map(fromApi) : [];
  }, [query.data]);
  // The gestures run outside React: they read what was last served from here.
  useEffect(() => {
    served = fromServer;
    client = queryClient;
  }, [fromServer, queryClient]);

  const cases = fromServer.map((one) => {
    const shown = ui.drafts[one.id] ?? one;
    const asked = ui.openId === one.id ? ui.move?.to : undefined;
    const held =
      asked && asked !== EXIT && awaitsConfirmation(moveStep(shown, asked))
        ? asked
        : undefined;
    const status: UsageStatus | undefined = ui.moving[one.id] ?? held;
    return status ? { ...shown, status } : shown;
  });
  const isManager = holds(user?.role, "MANAGER");
  const isSuper = isManager && ui.preview === null;
  const { filters } = ui;

  const champions = [
    ...new Map(
      cases
        .filter((one) => one.championId !== null)
        .map((one) => [one.championId as number, one.champion]),
    ),
  ]
    .map(([id, name]) => ({ id, name }))
    .sort((a, b) => a.name.localeCompare(b.name, "fr"));

  const mine = isSuper
    ? cases
    : isManager
      ? cases.filter((one) => one.championId === ui.preview)
      : cases;
  const visible = mine.filter(
    (one) =>
      (filters.poles.length === 0 || filters.poles.includes(one.pole)) &&
      (filters.levels.length === 0 ||
        (one.level !== null && filters.levels.includes(one.level))) &&
      (filters.categories.length === 0 ||
        filters.categories.includes(caseCategory(one) as SecurityCategory)) &&
      (filters.owners.length === 0 || filters.owners.includes(one.owner)),
  );

  return {
    ...ui,
    cases,
    isLoading: query.isLoading,
    today,
    isManager,
    isSuper,
    champions,
    previewName: champions.find((one) => one.id === ui.preview)?.name ?? null,
    mine,
    visible,
    opened: cases.find((one) => one.id === ui.openId) ?? null,
    owners: [...new Set(cases.map((one) => one.owner))].sort(),
    hasFilter:
      filters.poles.length +
        filters.levels.length +
        filters.categories.length +
        filters.owners.length >
      0,
  };
}

export type UsagesView = ReturnType<typeof useUsages>;
