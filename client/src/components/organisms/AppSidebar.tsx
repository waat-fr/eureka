"use client";

import { PanelLeft } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { Logo } from "@/components/atoms/Logo";
import { UserMenu } from "@/components/atoms/UserMenu";
import { Button } from "@/components/ui/button";
import { useCurrentUser } from "@/lib/api/queries";
import { bandsFor } from "@/lib/navigation";
import { toggleSidebar, useSidebarCollapsed } from "@/lib/sidebar-store";
import { useSignOut } from "@/lib/use-sign-out";

/**
 * Sidebar: navigation at the top, current user at the bottom.
 *
 * It folds into a band of icons to give its width back to the board. The
 * name stays visible as soon as it is unfolded: knowing which identity one
 * acts under is no detail.
 */
export function AppSidebar() {
  const pathname = usePathname();
  const { user } = useCurrentUser();
  const collapsed = useSidebarCollapsed();
  const signOut = useSignOut();

  return (
    <aside
      className={[
        // `min-w-0` lets the fold happen: a flex child refuses otherwise to
        // become narrower than its content.
        "flex h-screen min-w-0 shrink-0 flex-col overflow-hidden border-r border-slate-300 bg-white",
        collapsed ? "w-14" : "w-56",
      ].join(" ")}
    >
      <div
        className={[
          "flex shrink-0 items-center gap-2 px-3 py-4",
          collapsed ? "flex-col gap-3" : "justify-between",
        ].join(" ")}
      >
        <span className="flex min-w-0 items-center gap-2">
          <Logo className="size-6 shrink-0" />
          <span className={collapsed ? "sr-only" : "min-w-0"}>
            <span className="block text-sm font-semibold tracking-tight">
              Usages IA
            </span>
            <span className="block text-xs text-slate-500">WAAT</span>
          </span>
        </span>

        <Button
          variant="ghost"
          size="icon"
          aria-label={
            collapsed ? "Déplier la barre latérale" : "Replier la barre latérale"
          }
          aria-pressed={collapsed}
          title={collapsed ? "Déplier la barre latérale" : "Replier la barre latérale"}
          onClick={toggleSidebar}
          className="cursor-pointer"
        >
          <PanelLeft />
        </Button>
      </div>

      <nav
        aria-label="Navigation principale"
        className="min-h-0 flex-1 overflow-y-auto px-2"
      >
        {bandsFor(user?.role).map(({ band, label, screens }, rank) => (
          <div key={band} className={rank === 0 ? undefined : "mt-4"}>
            {label &&
              (collapsed ? (
                <hr aria-label={label} className="mx-2 mb-2 border-slate-200" />
              ) : (
                <h2 className="px-3 pb-1 text-[11px] font-medium tracking-wide text-slate-400 uppercase">
                  {label}
                </h2>
              ))}

            <ul className="flex flex-col gap-1">
              {screens.map(({ href, label: name, Icon }) => {
                const isActive = pathname === href;
                return (
                  <li key={href}>
                    <Link
                      href={href}
                      aria-current={isActive ? "page" : undefined}
                      title={collapsed ? name : undefined}
                      className={[
                        "flex cursor-pointer items-center gap-2.5 rounded-md py-2 text-sm transition-colors",
                        collapsed ? "justify-center px-0" : "px-3",
                        isActive
                          ? "bg-slate-100 font-medium text-slate-900"
                          : "text-slate-600 hover:bg-slate-50 hover:text-slate-900",
                      ].join(" ")}
                    >
                      <Icon className="size-4 shrink-0" />
                      <span className={collapsed ? "sr-only" : undefined}>{name}</span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>

      {user && (
        <div className="shrink-0">
          <UserMenu user={user} collapsed={collapsed} onSignOut={signOut} />
        </div>
      )}
    </aside>
  );
}
