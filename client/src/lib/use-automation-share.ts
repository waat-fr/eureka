"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useState, useSyncExternalStore } from "react";

import {
  answerAutomationShare,
  getGetAutomationShareReportQueryKey,
  getGetMyAutomationShareQueryKey,
  useGetAutomationShareReport,
  useGetMyAutomationShare,
} from "@/lib/api/generated/automation-share/automation-share";
import {
  AnswerAutomationShareRequestShare,
  type AutomationShareReportResponse,
  type MyAutomationShareResponse,
} from "@/lib/api/generated/model";

/**
 * « Combien de votre temps est allé à l'automatisation ce mois-ci ? »
 *
 * One answer a month, from the champions only: the share of their time spent
 * on AI and automation subjects, which their mission sets at 10 to 20 %.
 */

/** The answers offered, in the order they read. */
export const SHARES = Object.values(AnswerAutomationShareRequestShare);
export type Share = AnswerAutomationShareRequestShare;

/** « Plus tard » holds for the month it was said in, in this browser only. */
const KEY = "usages.automation-share.later";

const subscribers = new Set<() => void>();

function laterFor(): string | null {
  try {
    return window.localStorage.getItem(KEY);
  } catch {
    return null;
  }
}

function subscribe(callback: () => void) {
  subscribers.add(callback);
  return () => subscribers.delete(callback);
}

function putOff(month: string) {
  try {
    window.localStorage.setItem(KEY, month);
  } catch {
    // Without storage the question simply comes back on the next page.
  }
  subscribers.forEach((callback) => callback());
}

/** The current champion's question for the month, and how to answer it. */
export function useAutomationShare() {
  const queryClient = useQueryClient();
  const query = useGetMyAutomationShare();
  const mine = query.data?.data as MyAutomationShareResponse | undefined;
  const later = useSyncExternalStore(subscribe, laterFor, () => null);
  const [saving, setSaving] = useState(false);

  return {
    month: mine?.month ?? null,
    share: mine?.share ?? null,
    show: !!mine?.asked && mine.share === null && later !== mine.month,
    saving,
    async answer(share: Share) {
      if (!mine) return;
      setSaving(true);
      try {
        await answerAutomationShare({ month: mine.month, share });
        await queryClient.invalidateQueries({
          queryKey: getGetMyAutomationShareQueryKey(),
        });
        await queryClient.invalidateQueries({
          queryKey: getGetAutomationShareReportQueryKey(),
        });
      } finally {
        setSaving(false);
      }
    },
    later() {
      if (mine) putOff(mine.month);
    },
  };
}

/** What the champions answered for a month: the super champion's reading. */
export function useAutomationShareReport(month: string, enabled: boolean) {
  const query = useGetAutomationShareReport({ month }, { query: { enabled } });
  return query.data?.data as AutomationShareReportResponse | undefined;
}
