"use client";

import { useState } from "react";

import { ClearFilters } from "@/components/atoms/ClearFilters";
import { CountBar } from "@/components/atoms/CountBar";
import { AutomationShareReport } from "@/components/organisms/AutomationShareReport";
import { FilterSelect } from "@/components/atoms/FilterSelect";
import { PoleMark } from "@/components/atoms/PoleMark";
import { UsageStatusMark } from "@/components/atoms/UsageStatusMark";
import { PageLayout } from "@/components/organisms/PageLayout";
import { UsageModuleHeader } from "@/components/organisms/UsageModuleHeader";
import { UsagePanel } from "@/components/organisms/UsagePanel";
import { usageActions, useUsages } from "@/lib/use-usages";
import { PROVISIONAL, TEAM_SIZES } from "@/lib/usages/demo-cases";
import {
  crossTeamCases,
  deployedByPole,
  euros,
  leadTime,
  monthlySeries,
  peopleReached,
  quarterOf,
  returnOnCost,
} from "@/lib/usages/figures";
import { shortMonth } from "@/lib/usages/dates";
import { caseGain, expectedCaseGain, hours } from "@/lib/usages/gain";
import {
  EXIT_STATUSES,
  LEVELS,
  LEVEL_NAMES,
  STATUSES,
  type UsageStatus,
} from "@/lib/usages/model";
import { quadrant } from "@/lib/usages/qualification";

const money = (value: number) => `${Math.round(value).toLocaleString("fr-FR")} €`;

/**
 * « Chiffres IA »: the COMEX page of the référentiel KPI v2 — seven tiles —
 * and, beneath them, what the committee reads besides.
 */
export function UsageFiguresPage() {
  const usages = useUsages();
  const { today } = usages;
  // Read the page on a few cases only: the indicators then answer for them,
  // and the programme's own cost stays out of the return on cost.
  const [only, setOnly] = useState<string[]>([]);
  const cases =
    only.length > 0
      ? usages.cases.filter((one) => only.includes(one.id))
      : usages.cases;
  const programmeCost = only.length > 0 ? 0 : PROVISIONAL.programmeCostPerMonth;
  const months = monthlySeries(cases, today, 6);
  const series = months.map((one) => one.hours);
  const now = series[series.length - 1];
  const roc = returnOnCost(series, cases, PROVISIONAL.dailyRate, programmeCost);
  const poles = deployedByPole(cases);
  const deployed = poles.reduce((sum, one) => sum + one.count, 0);
  const people = peopleReached(cases);
  const cross = crossTeamCases(cases);
  const quarter = quarterOf(today);
  const lead = leadTime(cases, quarter);
  const previous = leadTime(cases, "T1 2027");
  const inTest = cases.filter((one) => one.status === "testing");
  const compared = cases.filter(
    (one) =>
      one.targets.length > 0 && ["kept", "recommended", "testing"].includes(one.status),
  );
  const waiting = cases
    .filter((one) => one.kind === "need" && ["need", "qualifying"].includes(one.status))
    .map((one) => ({
      one,
      reading:
        quadrant(
          one.qualification.hoursAtStake,
          one.qualification.effort,
          one.qualification.maturity,
        ) ?? "À qualifier",
    }));
  const exits = cases.filter(
    (one) => one.status === "abandoned" || one.status === "withdrawn",
  );
  const maxMonth = Math.max(...series, 1);

  return (
    <PageLayout
      header={
        <UsageModuleHeader
          title="Chiffres IA"
          subtitle="La page COMEX : les 7 indicateurs du référentiel KPI v2."
          usages={usages}
          canCreate={false}
        />
      }
    >
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <FilterSelect
          label="Cas d'usage"
          search="Rechercher un cas"
          options={usages.cases.map((one) => ({
            value: one.id,
            label: `${one.id} · ${one.name}`,
          }))}
          values={only}
          onChange={setOnly}
        />
        {only.length > 0 && <ClearFilters onClear={() => setOnly([])} />}
        {only.length > 0 && (
          <p className="ml-auto text-sm text-slate-500">
            Chiffres limités à {only.length} cas · coût du programme exclu du retour sur
            coût
          </p>
        )}
      </div>

      <dl className="grid grid-cols-[repeat(auto-fit,minmax(240px,1fr))] gap-3">
        <Tile code="X1" label="Heures rendues par mois" lead>
          <Value>
            {hours(now)} h{" "}
            <small className="text-sm font-normal text-slate-500">
              · {money(euros(now, PROVISIONAL.dailyRate))}
            </small>
          </Value>
          <Hint>
            TJM provisoire {PROVISIONAL.dailyRate}&nbsp;€{" "}
            <span className="rounded bg-amber-50 px-1 text-[10px] font-semibold text-amber-800 uppercase">
              à valider
            </span>{" "}
            · base 7 h
          </Hint>
          <div
            className="mt-2 flex h-16 items-end gap-1.5"
            aria-label="Heures rendues, mois par mois"
          >
            {months.map(({ month, hours: value }, index) => (
              <div
                key={month}
                className="flex flex-1 flex-col items-center gap-0.5"
                title={`${shortMonth(month)} : ${hours(value)} h`}
              >
                <div
                  className={`w-full rounded-t ${index === series.length - 1 ? "bg-[#2533EC]" : "bg-[#2533EC]/30"}`}
                  style={{ height: `${Math.max(2, (value / maxMonth) * 48)}px` }}
                />
                <span className="text-[10px] text-slate-500">{shortMonth(month)}</span>
              </div>
            ))}
          </div>
        </Tile>

        <Tile code="X2" label="Retour sur coût">
          <Value>
            {roc.ratio.toLocaleString("fr-FR", { maximumFractionDigits: 2 })}
          </Value>
          <Hint>
            {money(roc.given)} rendus ÷ {money(roc.cost)} de coût sur six mois · cible ≥
            1 au bilan annuel
          </Hint>
        </Tile>

        <Tile code="X3" label="Cas déployés, par pôle">
          <Value>
            {deployed}{" "}
            <small className="text-sm font-normal text-slate-500">
              · {poles.filter((one) => one.count > 0).length} pôles sur 6
            </small>
          </Value>
          <div className="mt-1 flex flex-col gap-1.5">
            {poles.map(({ pole, count }) => (
              <div key={pole} className="flex items-center justify-between text-xs">
                <PoleMark pole={pole} />
                <span className="font-medium tabular-nums text-slate-900">{count}</span>
              </div>
            ))}
          </div>
        </Tile>

        <Tile code="X4" label="Personnes concernées">
          <Value>
            {people.reduce((sum, one) => sum + one.people, 0)}{" "}
            <small className="text-sm font-normal text-slate-500">
              personnes, plancher
            </small>
          </Value>
          <div className="mt-1 flex flex-col gap-2">
            {people.map(({ team, people: count }) => {
              const size = TEAM_SIZES[team];
              const share = size ? Math.round((count / size) * 100) : 0;
              return (
                <CountBar
                  key={team}
                  label={`${team} · ${count}/${size ?? "?"}`}
                  count={share}
                  max={100}
                />
              );
            })}
          </div>
          <Hint>
            Part de l&apos;effectif de chaque équipe, en %. Effectifs fictifs en
            attendant le SIRH.
          </Hint>
        </Tile>

        <Tile code="X5" label="Cas d'usage inter-équipes">
          <Value>{cross.length}</Value>
          <Hint>
            {cross.map((one) => one.name).join(", ") || "Aucun"} · déployés, utilisés
            par au moins 2 équipes
          </Hint>
        </Tile>

        <Tile code="X6" label="Délai de l'idée à la mise en production">
          <Value>
            {lead.median !== null
              ? `${lead.median} j`
              : previous.median !== null
                ? `${previous.median} j`
                : "·"}
            {lead.median === null && previous.median !== null && (
              <small className="text-sm font-normal text-slate-500"> · T1 2027</small>
            )}
          </Value>
          <Hint>
            Médiane, de la création de la fiche au premier « Gardé ».{" "}
            {lead.count === 0 &&
              `Aucun cas déployé au ${quarter} pour l'instant ; ${previous.count} au T1.`}
          </Hint>
        </Tile>

        <Tile code="X7" label="Adoption et satisfaction" waiting>
          <Value muted>· %</Value>
          <Hint>
            Utilisent l&apos;IA chaque semaine · satisfaction. Issu de l&apos;enquête
            d&apos;adoption (E2), point de départ avant le lancement.
          </Hint>
        </Tile>
      </dl>

      <p className="mt-2 text-xs text-slate-500">
        Le référentiel KPI v2 compte les cas « Déployé » ; l&apos;outil suit U1.4, où ce
        statut s&apos;appelle « Gardé ». X1, X3, X5 et X6 comptent donc « Gardé » et «
        Recommandé ». Pas d&apos;ETP sur cette page.
      </p>

      <div className="mt-6">
        <AutomationShareReport today={today} />
      </div>

      <div className="mt-6 grid grid-cols-[repeat(auto-fit,minmax(300px,1fr))] gap-3">
        <Block title="Réalisé face à l'attendu">
          {compared.map((one) => (
            <div key={one.id} className="flex flex-col gap-1">
              <button
                type="button"
                onClick={() => usageActions.open(one.id, "targets")}
                className="cursor-pointer text-left text-sm font-medium text-slate-900 hover:underline"
              >
                {one.name}
              </button>
              <CountBar
                label={`Attendu · ${hours(expectedCaseGain(one))} h`}
                count={Math.round(expectedCaseGain(one))}
                max={20}
              />
              <CountBar
                label={`Réalisé · ${hours(caseGain(one))} h`}
                count={Math.round(caseGain(one))}
                max={20}
              />
            </div>
          ))}
          <p className="text-xs text-slate-500">
            En plus : {hours(inTest.reduce((sum, one) => sum + caseGain(one), 0))}{" "}
            h/mois en test, non comptées.
          </p>
        </Block>

        <Block title="Cas par statut">
          {(Object.keys(STATUSES) as UsageStatus[]).map((status) => (
            <div key={status} className="flex items-center justify-between text-sm">
              <UsageStatusMark status={status} />
              <span className="font-medium tabular-nums text-slate-900">
                {cases.filter((one) => one.status === status).length}
              </span>
            </div>
          ))}
        </Block>

        <Block title="Cas par type de réponse">
          {LEVELS.map((level) => (
            <CountBar
              key={level}
              label={LEVEL_NAMES[level]}
              count={
                cases.filter(
                  (one) => one.level === level && !EXIT_STATUSES.includes(one.status),
                ).length
              }
              max={cases.length / 2}
            />
          ))}
          <p className="text-xs text-slate-500">Hors sorties.</p>
        </Block>

        <Block title="Liste d'attente">
          {waiting.map(({ one, reading }) => (
            <button
              key={one.id}
              type="button"
              onClick={() => usageActions.open(one.id, "qualification")}
              className="flex cursor-pointer justify-between gap-3 border-b border-slate-100 py-1 text-left text-sm last:border-0 hover:bg-slate-50"
            >
              <span className="font-medium text-slate-900">{one.name}</span>
              <span className="shrink-0 text-xs text-slate-500">{reading}</span>
            </button>
          ))}
        </Block>

        <Block title="Abandons et retraits">
          {exits.map((one) => (
            <button
              key={one.id}
              type="button"
              onClick={() => usageActions.open(one.id, "history")}
              className="flex cursor-pointer flex-col border-b border-slate-100 py-1 text-left text-sm last:border-0 hover:bg-slate-50"
            >
              <span className="flex items-center gap-2 font-medium text-slate-900">
                <UsageStatusMark status={one.status} /> {one.name}
              </span>
              <span className="text-xs text-slate-500">
                {one.history[one.history.length - 1].reason}
              </span>
            </button>
          ))}
        </Block>
      </div>

      {usages.opened && (
        <UsagePanel
          usage={usages.opened}
          all={usages.cases}
          tab={usages.tab}
          move={usages.move}
          isSuper={usages.isSuper}
          isPreview={usages.previewName !== null}
          today={today}
        />
      )}
    </PageLayout>
  );
}

function Tile({
  code,
  label,
  lead,
  waiting,
  children,
}: {
  code: string;
  label: string;
  lead?: boolean;
  waiting?: boolean;
  children: React.ReactNode;
}) {
  return (
    <div
      className={`flex flex-col gap-0.5 rounded-lg border px-4 py-3 ${
        lead
          ? "border-[#2533EC] bg-[#EEEFFD]"
          : waiting
            ? "border-dashed border-slate-300"
            : "border-slate-200 bg-white"
      }`}
    >
      <dt className="text-xs text-slate-500">
        <span className="font-semibold text-[#2533EC]">{code}</span> {label}
      </dt>
      {children}
    </div>
  );
}

const Value = ({ children, muted }: { children: React.ReactNode; muted?: boolean }) => (
  <dd
    className={`mt-1 text-xl font-semibold tabular-nums ${muted ? "text-slate-300" : "text-slate-900"}`}
  >
    {children}
  </dd>
);

const Hint = ({ children }: { children: React.ReactNode }) => (
  <p className="text-xs text-slate-500">{children}</p>
);

function Block({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-2 rounded-lg border border-slate-200 px-4 py-3">
      <h2 className="text-sm font-semibold text-slate-900">{title}</h2>
      {children}
    </section>
  );
}
