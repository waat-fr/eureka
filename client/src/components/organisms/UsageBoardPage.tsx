"use client";

import {
  DndContext,
  DragOverlay,
  KeyboardSensor,
  PointerSensor,
  pointerWithin,
  useSensor,
  useSensors,
} from "@dnd-kit/core";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { UsageCard } from "@/components/molecules/UsageCard";
import { UsageFilters } from "@/components/molecules/UsageFilters";
import { NewUsagePanel } from "@/components/organisms/NewUsagePanel";
import { PageLayout } from "@/components/organisms/PageLayout";
import { UsageBoardColumn } from "@/components/organisms/UsageBoardColumn";
import { UsageModuleHeader } from "@/components/organisms/UsageModuleHeader";
import { UsagePanel } from "@/components/organisms/UsagePanel";
import { usageActions, useUsages } from "@/lib/use-usages";
import { BOARD_STATUSES, EXIT_STATUSES } from "@/lib/usages/model";
import { type MoveTarget } from "@/lib/usages/moves";

/**
 * « Tableau des usages »: the cases column by status, as the Kanban holds the
 * projects phase by phase. Dragging a card asks for the step its new status
 * is decided in; a click opens the case beside the board.
 */
export function UsageBoardPage() {
  const usages = useUsages();
  const router = useRouter();
  // The board is the super champion's: a champion, or a manager reading as
  // one, is sent to the list of their own sheets.
  const championView = !usages.isSuper && !usages.isLoading;
  useEffect(() => {
    if (championView) router.replace("/usages/cases");
  }, [championView, router]);
  const [dragged, setDragged] = useState<string | null>(null);
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } }),
    useSensor(KeyboardSensor),
  );
  const draggedCase = usages.cases.find((one) => one.id === dragged);

  return (
    <PageLayout
      innerScroll
      header={
        <UsageModuleHeader
          title={usages.isSuper ? "Tableau des usages" : "Mes fiches"}
          subtitle={
            usages.isSuper
              ? "Où en est chaque cas d'usage IA, statut par statut."
              : "Vos fiches du pôle Tertiaire, et où elles en sont."
          }
          usages={usages}
          canCreate={usages.previewName === null}
        />
      }
    >
      <div className="flex h-full flex-col">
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

        <DndContext
          sensors={sensors}
          collisionDetection={pointerWithin}
          onDragStart={(event) => setDragged(String(event.active.id))}
          onDragCancel={() => setDragged(null)}
          onDragEnd={(event) => {
            setDragged(null);
            if (event.over)
              usageActions.requestMove(
                String(event.active.id),
                event.over.id as MoveTarget,
              );
          }}
        >
          <div className="flex min-h-0 flex-1 gap-4 overflow-x-auto pb-4">
            {BOARD_STATUSES.map((status) => (
              <UsageBoardColumn
                key={status}
                id={status}
                cards={usages.visible.filter((one) => one.status === status)}
                today={usages.today}
                openId={usages.openId}
                canDrag={usages.isSuper}
                filtered={usages.hasFilter}
                onOpen={(id) => usageActions.open(id)}
              />
            ))}
            <UsageBoardColumn
              id="exit"
              cards={usages.visible.filter((one) => EXIT_STATUSES.includes(one.status))}
              today={usages.today}
              openId={usages.openId}
              canDrag={usages.isSuper}
              filtered={usages.hasFilter}
              onOpen={(id) => usageActions.open(id)}
              folded={!usages.exitsOpen}
              onToggle={usageActions.toggleExits}
            />
          </div>

          <DragOverlay dropAnimation={null}>
            {draggedCase && (
              <div className="w-64 scale-[1.02] rotate-2 cursor-grabbing">
                <UsageCard usage={draggedCase} today={usages.today} isDragging />
              </div>
            )}
          </DragOverlay>
        </DndContext>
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
