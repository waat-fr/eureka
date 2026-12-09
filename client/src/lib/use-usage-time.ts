"use client";

import type { UsageTimeEntryResponse } from "@/lib/api/generated/model";
import { useListUsageCaseTime } from "@/lib/api/generated/usages/usages";

/** The hours declared on a case, by whom and for which month, newest first. */
export function useUsageTime(code: string) {
  const query = useListUsageCaseTime(code);
  const data = query.data?.data;
  const entries = (Array.isArray(data) ? (data as UsageTimeEntryResponse[]) : [])
    .slice()
    .sort((a, b) => b.month.localeCompare(a.month));
  return { isLoading: query.isLoading, entries };
}
