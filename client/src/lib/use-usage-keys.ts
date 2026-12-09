"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { revokeApiKey } from "@/lib/api/generated/api-keys/api-keys";
import type { ApiKeyResponse, MintedApiKeyResponse } from "@/lib/api/generated/model";
import {
  getListUsageCaseKeysQueryKey,
  getListUsageCasesQueryKey,
  mintUsageCaseKey,
  useListUsageCaseKeys,
} from "@/lib/api/generated/usages/usages";
import { mutationResult } from "@/lib/api/queries";
import { sortKeys } from "@/lib/api-keys";

/**
 * The keys an automation reports a case's runs with: one per automation,
 * bound to the case and, if need be, to one of its targets. Only a manager
 * reads or mints them; the secret is shown once, on minting.
 */
export function useUsageKeys(code: string, enabled: boolean) {
  const queryClient = useQueryClient();
  const query = useListUsageCaseKeys(code, { query: { enabled } });
  const data = query.data?.data;
  const keys = sortKeys(Array.isArray(data) ? (data as ApiKeyResponse[]) : []);
  const [minted, setMinted] = useState<MintedApiKeyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    await queryClient.invalidateQueries({
      queryKey: getListUsageCaseKeysQueryKey(code),
    });
    await queryClient.invalidateQueries({ queryKey: getListUsageCasesQueryKey() });
  }

  return {
    keys,
    isLoading: query.isLoading,
    minted,
    error,
    dismissMinted: () => setMinted(null),
    async mint(name: string, targetName: string | null) {
      try {
        const created = mutationResult<MintedApiKeyResponse>(
          await mintUsageCaseKey(code, { name, target_name: targetName }),
        );
        setMinted(created);
        setError(null);
        await refresh();
      } catch (failure) {
        setError(
          failure instanceof Error ? failure.message : "La clé n'a pas pu être créée.",
        );
      }
    },
    async revoke(id: number) {
      try {
        await revokeApiKey(id);
        setError(null);
        await refresh();
      } catch (failure) {
        setError(
          failure instanceof Error
            ? failure.message
            : "La clé n'a pas pu être révoquée.",
        );
      }
    },
  };
}
