"use client";

import { ExternalLink, X } from "lucide-react";

import { LevelMark } from "@/components/atoms/LevelMark";
import { OwnerMark } from "@/components/atoms/OwnerMark";
import { PoleMark } from "@/components/atoms/PoleMark";
import { SecurityCategoryMark } from "@/components/atoms/SecurityCategoryMark";
import { SidePanel } from "@/components/atoms/SidePanel";
import { UsageStatusMark } from "@/components/atoms/UsageStatusMark";
import { UsageCheckpointTab } from "@/components/organisms/UsageCheckpointTab";
import { UsageConnectionTab } from "@/components/organisms/UsageConnectionTab";
import { UsageEntryTab } from "@/components/organisms/UsageEntryTab";
import { UsageHistoryTab } from "@/components/organisms/UsageHistoryTab";
import { UsageMovePrompt } from "@/components/organisms/UsageMovePrompt";
import { UsageQualificationTab } from "@/components/organisms/UsageQualificationTab";
import { UsageTargetsTab } from "@/components/organisms/UsageTargetsTab";
import { UsageTimeTab } from "@/components/organisms/UsageTimeTab";
import { Input } from "@/components/ui/input";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { usageActions, type PendingMove, type UsageTab } from "@/lib/use-usages";
import { nextDue } from "@/lib/usages/schedule";
import { caseCategory } from "@/lib/usages/category";
import { longDate } from "@/lib/usages/dates";
import { caseGain, hours } from "@/lib/usages/gain";
import { CHOICE } from "@/lib/usages/field";
import {
  EXIT_STATUSES,
  LEVELS,
  LEVEL_NAMES,
  POLES,
  STATUSES,
  type Level,
  type Pole,
  type UsageCase,
  type UsageStatus,
} from "@/lib/usages/model";
import { EXIT } from "@/lib/usages/moves";

interface UsagePanelProps {
  usage: UsageCase;
  all: UsageCase[];
  tab: UsageTab;
  move: PendingMove | null;
  isSuper: boolean;
  /** A manager reading as a champion: nothing is written from a preview. */
  isPreview?: boolean;
  today: string;
}

const TABS: [UsageTab, string][] = [
  ["entry", "Fiche"],
  ["qualification", "Qualification"],
  ["checkpoint", "Développement"],
  ["targets", "Cibles et gain"],
  ["time", "Temps passé"],
  ["connection", "Branchement"],
  ["history", "Historique"],
];

/**
 * A use case opened beside the board, as a project opens beside the Kanban:
 * what it is above, the tabs below, the board still readable behind the veil.
 */
export function UsagePanel({
  usage,
  all,
  tab,
  move,
  isSuper,
  isPreview = false,
  today,
}: UsagePanelProps) {
  const due = nextDue(usage);
  const gain = usage.targets.length > 0 ? caseGain(usage) : null;
  const writes = isSuper && !isPreview;
  const edit = (change: (one: UsageCase) => void) =>
    usageActions.edit(usage.id, change);
  const moveTo = (status: UsageStatus) =>
    void usageActions.requestMove(
      usage.id,
      EXIT_STATUSES.includes(status) ? EXIT : status,
    );

  return (
    <SidePanel label={usage.name} onClose={usageActions.close}>
      <header className="border-b border-slate-200 px-5 pt-4">
        <div className="flex items-start gap-2">
          <div className="min-w-0 flex-1">
            <p className="text-xs tabular-nums text-slate-400">
              {usage.id} · {usage.kind === "need" ? "Besoin" : "Cas mis en place"} ·
              déposé le {longDate(usage.createdOn)}
            </p>
            {writes ? (
              <Input
                aria-label="Nom du cas"
                value={usage.name}
                onChange={(event) =>
                  edit((one) => {
                    one.name = event.target.value;
                  })
                }
                className="mt-0.5 h-auto border-transparent px-1 py-0.5 -ml-1 text-lg font-semibold text-slate-900 shadow-none hover:border-slate-300 md:text-lg"
              />
            ) : (
              <h2 className="text-lg font-semibold text-slate-900">{usage.name}</h2>
            )}
          </div>
          <button
            type="button"
            aria-label="Fermer"
            onClick={usageActions.close}
            className="cursor-pointer rounded p-1 text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="size-4" aria-hidden />
          </button>
        </div>

        <dl className="mt-3 grid grid-cols-4 gap-x-4 gap-y-2 text-sm">
          <Fact term="Statut">
            {writes ? (
              <select
                aria-label="Statut"
                className={`${CHOICE} w-full`}
                value={usage.status}
                onChange={(event) => moveTo(event.target.value as UsageStatus)}
              >
                {(Object.keys(STATUSES) as UsageStatus[])
                  .filter((status) => status !== "project" || usage.status === status)
                  .map((status) => (
                    <option key={status} value={status}>
                      {STATUSES[status].label}
                    </option>
                  ))}
              </select>
            ) : (
              <UsageStatusMark status={usage.status} />
            )}
          </Fact>
          <Fact term="Pôle">
            {writes ? (
              <select
                aria-label="Pôle"
                className={`${CHOICE} w-full`}
                value={usage.pole}
                onChange={(event) =>
                  edit((one) => {
                    one.pole = event.target.value as Pole;
                  })
                }
              >
                {POLES.map((pole) => (
                  <option key={pole.value} value={pole.value}>
                    {pole.label}
                  </option>
                ))}
              </select>
            ) : (
              <PoleMark pole={usage.pole} />
            )}
          </Fact>
          <Fact term="Type de réponse">
            {writes ? (
              <select
                aria-label="Type de réponse"
                className={`${CHOICE} w-full`}
                value={usage.level ?? ""}
                onChange={(event) =>
                  edit((one) => {
                    one.level = (event.target.value || null) as Level | null;
                  })
                }
              >
                <option value="">À définir</option>
                {LEVELS.map((level) => (
                  <option key={level} value={level}>
                    {LEVEL_NAMES[level]}
                  </option>
                ))}
              </select>
            ) : usage.level ? (
              <LevelMark level={usage.level} />
            ) : (
              "·"
            )}
          </Fact>
          <Fact term="Catégorie">
            {caseCategory(usage) ? (
              <SecurityCategoryMark category={caseCategory(usage)} withLabel />
            ) : (
              "·"
            )}
          </Fact>
          <Fact term="Propriétaire">
            {writes ? (
              <Input
                aria-label="Propriétaire"
                value={usage.owner}
                placeholder="À nommer"
                onChange={(event) =>
                  edit((one) => {
                    one.owner = event.target.value;
                  })
                }
                className="h-8"
              />
            ) : (
              <OwnerMark owner={usage.owner} />
            )}
          </Fact>
          <Fact term="Gain">
            <span className="tabular-nums">
              {gain !== null ? `${hours(gain)} h/mois` : "·"}
            </span>
          </Fact>
          <Fact term={due?.label ?? "Échéance"}>
            <span className={`tabular-nums `}>{due ? longDate(due.date) : "·"}</span>
          </Fact>
        </dl>

        <Tabs
          value={tab}
          onValueChange={(value) => usageActions.setTab(value as UsageTab)}
          className="mt-3"
        >
          <TabsList variant="line" className="w-full justify-start">
            {TABS.map(([value, label]) => (
              <TabsTrigger
                key={value}
                value={value}
                className="flex-none cursor-pointer"
              >
                {label}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto px-5 py-4">
        {move && isSuper && (
          <UsageMovePrompt
            key={usage.id}
            usage={usage}
            candidates={all.filter(
              (one) => one.id !== usage.id && !EXIT_STATUSES.includes(one.status),
            )}
          />
        )}

        {usage.status === "project" && (
          <div className="mb-4 flex items-center justify-between gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-600">
            Confié à Engineering. Suivi dans le board Monday « Projets Dev &
            Automatisation ».
            <span
              title="Lien à renseigner"
              className="flex shrink-0 items-center gap-1 text-[#2533EC]"
            >
              <ExternalLink className="size-3.5" aria-hidden />
              Monday
            </span>
          </div>
        )}
        {usage.status === "kept" && isSuper && !move && (
          <div className="mb-4 flex items-center justify-between gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-600">
            Gardé pour sa cible.
            <button
              type="button"
              onClick={() => void usageActions.requestMove(usage.id, "recommended")}
              className="shrink-0 cursor-pointer text-[#2533EC] hover:underline"
            >
              Recommander à d&apos;autres équipes
            </button>
          </div>
        )}
        {usage.mergedInto && (
          <p className="mb-4 text-sm text-slate-600">
            Rattaché à{" "}
            <button
              type="button"
              onClick={() => usageActions.open(usage.mergedInto!)}
              className="cursor-pointer text-[#2533EC] hover:underline"
            >
              {usage.mergedInto}
            </button>
            .
          </p>
        )}

        {tab === "entry" && <UsageEntryTab usage={usage} editable={writes} />}
        {tab === "qualification" && (
          <UsageQualificationTab usage={usage} editable={isSuper} />
        )}
        {tab === "checkpoint" && <UsageCheckpointTab usage={usage} editable={writes} />}
        {tab === "targets" && <UsageTargetsTab usage={usage} editable={isSuper} />}
        {tab === "time" && (
          <UsageTimeTab usage={usage} today={today} canDeclare={!isPreview} />
        )}
        {tab === "connection" && (
          <UsageConnectionTab usage={usage} today={today} editable={isSuper} />
        )}
        {tab === "history" && <UsageHistoryTab usage={usage} />}
      </div>
    </SidePanel>
  );
}

function Fact({ term, children }: { term: string; children: React.ReactNode }) {
  return (
    <div className="min-w-0">
      <dt className="text-xs text-slate-500">{term}</dt>
      <dd className="mt-0.5 font-medium text-slate-900">{children}</dd>
    </div>
  );
}
