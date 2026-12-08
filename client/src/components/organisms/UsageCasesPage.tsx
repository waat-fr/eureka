"use client";

import { LevelMark } from "@/components/atoms/LevelMark";
import { OwnerMark } from "@/components/atoms/OwnerMark";
import { PoleMark } from "@/components/atoms/PoleMark";
import { SecurityCategoryMark } from "@/components/atoms/SecurityCategoryMark";
import { UsageStatusMark } from "@/components/atoms/UsageStatusMark";
import { UsageFilters } from "@/components/molecules/UsageFilters";
import { NewUsagePanel } from "@/components/organisms/NewUsagePanel";
import { PageLayout } from "@/components/organisms/PageLayout";
import { UsageModuleHeader } from "@/components/organisms/UsageModuleHeader";
import { UsagePanel } from "@/components/organisms/UsagePanel";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { STRONG_SEPARATOR, TABLE_FRAME, TABLE_HEADER } from "@/lib/table-frame";
import { usageActions, useUsages } from "@/lib/use-usages";
import { nextDue } from "@/lib/usages/schedule";
import { caseCategory } from "@/lib/usages/category";
import { longDate } from "@/lib/usages/dates";
import { caseGain, hours } from "@/lib/usages/gain";

/** « Cas d'usage »: the whole register, exits included, read as every list of Ganesh reads. */
export function UsageCasesPage() {
  const usages = useUsages();

  return (
    <PageLayout
      header={
        <UsageModuleHeader
          title={usages.isSuper ? "Cas d'usage" : "Mes fiches"}
          subtitle={
            usages.isSuper
              ? "Le registre complet, sorties comprises."
              : "Les fiches déposées, et où elles en sont. La qualification et les décisions sont prises par le super champion."
          }
          usages={usages}
          canCreate={usages.previewName === null}
        />
      }
    >
      <UsageFilters
        filters={usages.filters}
        owners={usages.owners}
        showOwners={usages.isSuper}
        hasFilter={usages.hasFilter}
        visible={usages.visible.length}
        total={usages.mine.length}
        onChange={usageActions.setFilters}
        onClear={usageActions.clearFilters}
      />
      <div className="[&_[data-slot=table-container]]:overflow-visible">
        <Table className={`border-separate border-spacing-0 ${TABLE_FRAME}`}>
          <TableHeader className={TABLE_HEADER}>
            <TableRow>
              <TableHead className={STRONG_SEPARATOR}>Cas</TableHead>
              <TableHead>Pôle</TableHead>
              <TableHead>Statut</TableHead>
              <TableHead>Niveau</TableHead>
              <TableHead>Catégorie</TableHead>
              <TableHead>Propriétaire</TableHead>
              <TableHead className="text-right">h/mois</TableHead>
              <TableHead className="text-right">Échéance</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {usages.visible.map((one) => {
              const due = nextDue(one);
              return (
                <TableRow key={one.id} className="group bg-slate-50 hover:bg-slate-100">
                  <TableCell
                    className={`w-[320px] bg-white py-2 group-hover:bg-slate-50 ${STRONG_SEPARATOR}`}
                  >
                    <button
                      type="button"
                      onClick={() => usageActions.open(one.id)}
                      className="cursor-pointer text-left font-medium hover:underline"
                    >
                      {one.name}
                    </button>
                    <span className="flex flex-wrap items-center gap-x-3 text-xs text-slate-400">
                      {one.id}
                    </span>
                  </TableCell>
                  <TableCell>
                    <PoleMark pole={one.pole} />
                  </TableCell>
                  <TableCell>
                    <UsageStatusMark status={one.status} />
                  </TableCell>
                  <TableCell>
                    <LevelMark level={one.level} />
                  </TableCell>
                  <TableCell>
                    <SecurityCategoryMark category={caseCategory(one)} />
                  </TableCell>
                  <TableCell>
                    <OwnerMark owner={one.owner} />
                  </TableCell>
                  <TableCell className="text-right tabular-nums">
                    {one.targets.length > 0 ? hours(caseGain(one)) : "·"}
                  </TableCell>
                  <TableCell className={`text-right tabular-nums text-slate-500`}>
                    {due ? longDate(due.date) : "·"}
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </div>

      {usages.opened && (
        <UsagePanel
          usage={usages.opened}
          all={usages.cases}
          tab={usages.tab}
          move={usages.move}
          isSuper={usages.isSuper}
          isPreview={usages.previewName !== null}
          today={usages.today}
        />
      )}
      {usages.creating && (
        <NewUsagePanel isSuper={usages.isSuper} today={usages.today} />
      )}
    </PageLayout>
  );
}
