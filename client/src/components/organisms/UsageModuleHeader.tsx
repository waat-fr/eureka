"use client";

import { Plus, X } from "lucide-react";

import { PageHeader } from "@/components/atoms/PageHeader";
import { RoleSwitch } from "@/components/atoms/RoleSwitch";
import { Button } from "@/components/ui/button";
import { type UsagesView, usageActions } from "@/lib/use-usages";
import { PRIMARY } from "@/lib/usages/field";

interface UsageModuleHeaderProps {
  title: string;
  subtitle: string;
  usages: Pick<
    UsagesView,
    "isManager" | "preview" | "champions" | "previewName" | "error"
  >;
  /** What only this screen adds, before the new sheet. */
  extra?: React.ReactNode;
  canCreate?: boolean;
}

/**
 * The header the screens of the module share, so its actions never move.
 *
 * A manager may read the tool as one champion sees it; the strip above says
 * so for as long as it lasts, since a manager who forgot would wonder where
 * the other cases went. A save that failed is said there too.
 */
export function UsageModuleHeader({
  title,
  subtitle,
  usages,
  extra,
  canCreate = true,
}: UsageModuleHeaderProps) {
  return (
    <>
      {(usages.isManager || usages.error) && (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-dashed border-[#6265EE]/30 pb-3">
          <span className="text-xs text-slate-500">
            {usages.previewName
              ? `Aperçu : ce que voit ${usages.previewName}, en lecture seule.`
              : ""}
          </span>
          {usages.isManager && (
            <RoleSwitch
              preview={usages.preview}
              champions={usages.champions}
              onChange={usageActions.preview}
            />
          )}
          {usages.error && (
            <p
              role="alert"
              className="flex w-full items-center justify-between rounded-md border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-900"
            >
              {usages.error}
              <button
                type="button"
                aria-label="Fermer le message"
                onClick={usageActions.dismissError}
                className="cursor-pointer rounded p-0.5 hover:bg-red-100"
              >
                <X className="size-3.5" aria-hidden />
              </button>
            </p>
          )}
        </div>
      )}
      <PageHeader
        title={title}
        subtitle={subtitle}
        actions={
          (extra || canCreate) && (
            <>
              {extra}
              {canCreate && (
                <Button className={PRIMARY} onClick={usageActions.startCreating}>
                  <Plus aria-hidden />
                  Nouvelle fiche
                </Button>
              )}
            </>
          )
        }
      />
    </>
  );
}
