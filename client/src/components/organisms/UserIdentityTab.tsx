"use client";

import { useState } from "react";

import { DeactivateUserDialog } from "@/components/atoms/DeactivateUserDialog";
import { InlineTextField } from "@/components/atoms/InlineTextField";
import { OptionPicker } from "@/components/atoms/OptionPicker";
import { RolePicker } from "@/components/atoms/RolePicker";
import { SheetRow } from "@/components/atoms/SheetRow";
import { SheetSectionTitle } from "@/components/atoms/SheetSectionTitle";
import { StatusBadge } from "@/components/atoms/StatusBadge";
import type {
  Role,
  UpdateUserIdentityRequest,
  UserResponse,
} from "@/lib/api/generated/model";
import { DEPARTMENTS } from "@/lib/departments";
import { keptTeam, teamsOf } from "@/lib/teams";
import { formatParisDateTime } from "@/lib/instants";
import { since } from "@/lib/relative-dates";

interface UserIdentityTabProps {
  user: UserResponse;
  /**
   * The roles the person reading may hand this account. Empty when they may
   * hand none — a teammate reading, or a manager reading an admin's row.
   */
  assignableRoles: Role[];
  /** False on one's own account: nobody cuts off their own access. */
  canChangeStatus: boolean;
  /** Writing who a teammate is stays with the managers, like the role. */
  editable: boolean;
  onChangeRole: (userId: number, role: Role) => void | Promise<void>;
  onSetActive: (userId: number, is_active: boolean) => void | Promise<void>;
  onUpdateIdentity: (
    user: UserResponse,
    change: UpdateUserIdentityRequest,
  ) => void | Promise<void>;
  /** Injected: a render dated by `new Date()` could not be tested. */
  now: Date;
}

/**
 * Who the account is.
 *
 * The account comes from Entra and cannot be edited here — only what the tool
 * decides of it: who is behind it, where they work, the role and the access.
 */
export function UserIdentityTab({
  user,
  assignableRoles,
  canChangeStatus,
  editable,
  onChangeRole,
  onSetActive,
  onUpdateIdentity,
  now,
}: UserIdentityTabProps) {
  const [askingDeactivation, setAskingDeactivation] = useState(false);
  const teams = teamsOf(user.department);

  return (
    <div>
      <SheetSectionTitle>Compte</SheetSectionTitle>

      <SheetRow title="Email">
        {/* First, because it is the only thing that never moves: Entra's
            address identifies the account, everything below describes who
            holds it. */}
        <span className="text-sm text-slate-700">{user.email}</span>
      </SheetRow>

      <SheetRow title="Prénom">
        <InlineTextField
          value={user.first_name}
          label="Prénom"
          editable={editable}
          onChange={(first_name) => onUpdateIdentity(user, { first_name })}
        />
      </SheetRow>

      <SheetRow title="Nom">
        <InlineTextField
          value={user.last_name}
          label="Nom"
          editable={editable}
          onChange={(last_name) => onUpdateIdentity(user, { last_name })}
        />
      </SheetRow>

      <SheetRow title="Département">
        {/* One department: one works in a department, one does not belong to
            two. */}
        <OptionPicker
          value={user.department}
          options={DEPARTMENTS}
          label="Département"
          editable={editable}
          onChange={(department) =>
            onUpdateIdentity(user, {
              department,
              team: keptTeam(user.team, department),
            })
          }
        />
      </SheetRow>

      {/* Only where the department is cut into teams: most have not said
          how they are divided, and a row offering nothing would ask for an
          answer nobody can give. */}
      {teams.length > 0 && (
        <SheetRow title="Équipe">
          <OptionPicker
            value={user.team}
            options={teams}
            label="Équipe"
            editable={editable}
            onChange={(team) => onUpdateIdentity(user, { team })}
          />
        </SheetRow>
      )}

      <SheetRow title="Rôle">
        <RolePicker
          role={user.role}
          choices={assignableRoles}
          onChange={(role) => onChangeRole(user.id, role)}
        />
      </SheetRow>

      <SheetRow title="Statut">
        <StatusBadge
          is_active={user.is_active}
          modifiable={canChangeStatus}
          // Cutting off access is confirmed; restoring it takes nothing from
          // anyone.
          onToggle={(is_active) =>
            is_active ? onSetActive(user.id, true) : setAskingDeactivation(true)
          }
        />
      </SheetRow>

      <SheetRow title="Dernière connexion">
        {/* An account that never came is not « long ago »: it never came. */}
        {user.last_login_at ? (
          <span className="text-sm text-slate-700">
            {since(user.last_login_at, now)}
            <span className="ml-2 text-xs text-slate-400">
              {formatParisDateTime(user.last_login_at)}
            </span>
          </span>
        ) : (
          <span className="text-sm text-slate-400">Jamais</span>
        )}
      </SheetRow>

      <DeactivateUserDialog
        open={askingDeactivation}
        onOpenChange={setAskingDeactivation}
        name={user.display_name}
        onConfirm={() => {
          setAskingDeactivation(false);
          return onSetActive(user.id, false);
        }}
      />
    </div>
  );
}
