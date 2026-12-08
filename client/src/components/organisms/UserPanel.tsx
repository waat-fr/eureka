"use client";

import { X } from "lucide-react";

import { SidePanel } from "@/components/atoms/SidePanel";
import { UserAvatar } from "@/components/atoms/UserAvatar";
import { UserAuditTab } from "@/components/organisms/UserAuditTab";
import { UserIdentityTab } from "@/components/organisms/UserIdentityTab";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import type {
  Role,
  UpdateUserIdentityRequest,
  UserResponse,
} from "@/lib/api/generated/model";

interface UserPanelProps {
  user: UserResponse;
  /** The roles the person reading may hand this account; empty for none. */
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
  onClose: () => void;
}

/**
 * A teammate, opened beside the list.
 *
 * Two facets: who the account is, and everything the register holds on
 * them — what they did and what was done to them. The journal is only read
 * once opened: a panel one opens to change a role asks the API for nothing.
 *
 * The list behind stays visible, so one compares two colleagues without
 * walking back through a page each time.
 */
export function UserPanel({
  user,
  assignableRoles,
  canChangeStatus,
  editable,
  onChangeRole,
  onSetActive,
  onUpdateIdentity,
  now,
  onClose,
}: UserPanelProps) {
  return (
    <SidePanel label={user.display_name} onClose={onClose}>
      <header className="flex items-center gap-2 border-b border-slate-200 px-5 py-4">
        <UserAvatar
          initials={user.initials}
          name={user.display_name}
          dimmed={!user.is_active}
        />
        <h2 className="min-w-0 flex-1 truncate text-lg font-semibold text-slate-900">
          {user.display_name}
        </h2>

        <button
          type="button"
          aria-label="Fermer"
          onClick={onClose}
          className="cursor-pointer rounded p-1 text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-700"
        >
          <X className="size-4" aria-hidden />
        </button>
      </header>

      <div className="flex min-h-0 flex-1 flex-col overflow-y-auto px-5 py-4">
        <Tabs defaultValue="identity" className="flex min-h-0 flex-1 flex-col gap-4">
          <TabsList className="shrink-0">
            <TabsTrigger value="identity" className="cursor-pointer">
              Informations
            </TabsTrigger>
            <TabsTrigger value="audit" className="cursor-pointer">
              Journal
            </TabsTrigger>
          </TabsList>

          <TabsContent value="identity">
            <UserIdentityTab
              user={user}
              assignableRoles={assignableRoles}
              canChangeStatus={canChangeStatus}
              editable={editable}
              onChangeRole={onChangeRole}
              onSetActive={onSetActive}
              onUpdateIdentity={onUpdateIdentity}
              now={now}
            />
          </TabsContent>

          <TabsContent value="audit">
            <UserAuditTab userId={user.id} />
          </TabsContent>
        </Tabs>
      </div>
    </SidePanel>
  );
}
