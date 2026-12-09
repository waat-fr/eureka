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
import { UsageTestTab } from "@/components/organisms/UsageTestTab";
import { UsageTimeTab } from "@/components/organisms/UsageTimeTab";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { usageActions, type PendingMove, type UsageTab } from "@/lib/use-usages";
import { nextDue } from "@/lib/usages/schedule";
import { caseCategory } from "@/lib/usages/category";
import { longDate } from "@/lib/usages/dates";
import { caseGain, hours } from "@/lib/usages/gain";
import { EXIT_STATUSES, type UsageCase } from "@/lib/usages/model";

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
  ["checkpoint", "Sécurisation"],
  ["test", "Test"],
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
  const proposed =
    move && usage.status === "testing"
      ? (({ kept: "keep", recommended: "recommend", abandoned: "abandon" } as const)[
          move.to as "kept" | "recommended" | "abandoned"
        ] ?? null)
      : null;

  return (
    <SidePanel label={usage.name} onClose={usageActions.close}>
      <header className="border-b border-slate-200 px-5 pt-4">
        <div className="flex items-start gap-2">
          <div className="min-w-0 flex-1">
            <p className="text-xs tabular-nums text-slate-400">
              {usage.id} · {usage.kind === "need" ? "Besoin" : "Cas mis en place"} ·
              déposé le {longDate(usage.createdOn)}
            </p>
            <h2 className="text-lg font-semibold text-slate-900">{usage.name}</h2>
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
            <UsageStatusMark status={usage.status} />
          </Fact>
          <Fact term="Pôle">
            <PoleMark pole={usage.pole} />
          </Fact>
          <Fact term="Niveau">
            {usage.level ? <LevelMark level={usage.level} /> : "·"}
          </Fact>
          <Fact term="Catégorie">
            {caseCategory(usage) ? (
              <SecurityCategoryMark category={caseCategory(usage)} withLabel />
            ) : (
              "·"
            )}
          </Fact>
          <Fact term="Propriétaire">
            <OwnerMark owner={usage.owner} />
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
            key={`${usage.id}:${move.to}`}
            usage={usage}
            to={move.to}
            today={today}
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

        {tab === "entry" && <UsageEntryTab usage={usage} />}
        {tab === "qualification" && (
          <UsageQualificationTab usage={usage} editable={isSuper} />
        )}
        {tab === "checkpoint" && (
          <UsageCheckpointTab usage={usage} canOverride={isSuper} />
        )}
        {tab === "test" && (
          <UsageTestTab
            key={`${usage.id}:${proposed ?? ""}`}
            usage={usage}
            today={today}
            editable={isSuper}
            proposed={proposed}
          />
        )}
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
