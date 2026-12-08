"use client";

import { AppSidebar } from "@/components/organisms/AppSidebar";
import { AutomationShareReminder } from "@/components/organisms/AutomationShareReminder";
import { useCurrentUser } from "@/lib/api/queries";

/**
 * The frame every screen is read in, once someone is signed in.
 *
 * It draws nothing until it knows who is there. A guest — what anybody is on
 * their first sign-in — is told their access is waiting: the tool is for the
 * champions and the super champion, and somebody has to say who they are.
 */
export function AppFrame({ children }: Readonly<{ children: React.ReactNode }>) {
  const { user, isLoading } = useCurrentUser();

  if (isLoading || !user) return null;

  if (user.role === "GUEST") {
    return (
      <main className="flex min-h-screen items-center justify-center p-6">
        <div className="max-w-md text-center">
          <h1 className="text-lg font-semibold">Accès en attente</h1>
          <p className="mt-2 text-sm text-slate-600">
            L&apos;outil des usages est réservé aux champions IA et au super champion.
            Votre compte sera ouvert dès qu&apos;un responsable vous aura donné un rôle.
          </p>
        </div>
      </main>
    );
  }

  return (
    <div className="flex min-h-screen">
      <AppSidebar />
      <div className="min-w-0 flex-1">{children}</div>
      {/* In the frame: the monthly question reaches a champion on whatever
          screen they are reading, and asks nobody else. */}
      <AutomationShareReminder />
    </div>
  );
}
