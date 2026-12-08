/**
 * Application wrappers around the hooks Orval generates.
 *
 * Orval types `data` as the union of the success and of the errors declared in
 * the OpenAPI. But `bffFetcher` raises an `ApiError` as soon as the response is
 * not 2xx: when a hook exposes data, it is always the success data. This file
 * is the only place that knowledge is applied, rather than scattering type
 * casts across the components.
 */
import type { UserResponse } from "@/lib/api/generated/model";
import { useGetMe, useListUsers } from "@/lib/api/generated/users/users";

function successOf<T>(response: { data: unknown } | undefined): T | undefined {
  return response?.data as T | undefined;
}

/** Same reasoning for the result of a mutation. */
export function mutationResult<T>(response: { data: unknown }): T {
  return response.data as T;
}

/** The current user. */
export function useCurrentUser() {
  const query = useGetMe();
  return { ...query, user: successOf<UserResponse>(query.data) };
}

/**
 * The teammates.
 *
 * Active ones only by default: anywhere other than the management screen, a
 * deactivated teammate has no business being offered.
 */
export function useTeammates(includeInactive = false, enabled = true) {
  const query = useListUsers(includeInactive ? { include_inactive: true } : undefined, {
    query: { enabled },
  });
  return { ...query, teammates: successOf<UserResponse[]>(query.data) ?? [] };
}
