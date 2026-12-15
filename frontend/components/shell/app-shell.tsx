"use client";

import { useQueryClient } from "@tanstack/react-query";
import { CalendarCheck, ChartLine, LogOut, Menu, Settings, Shapes } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { type ReactNode, useEffect, useState } from "react";
import { BrandMark } from "@/components/brand-mark";
import { LanguageSwitch } from "@/components/language-switch";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/states";
import { authClient } from "@/lib/auth/client";
import { useSessionStatus } from "@/lib/auth/use-session";
import { type MessageKey, useT } from "@/lib/i18n";
import { setLocale, setTheme } from "@/lib/preferences";
import { useMe, useUpdateMe } from "@/lib/queries";
import { cn } from "@/lib/utils";

type NavItem = { href: string; label: MessageKey; icon: typeof Menu; also?: string[] };

const NAV: NavItem[] = [
  { href: "/dashboard/", label: "nav.dashboard", icon: CalendarCheck },
  {
    href: "/workspaces/",
    label: "nav.workspaces",
    icon: Shapes,
    also: ["/workspace/", "/document/", "/chat/", "/summary/", "/quiz/", "/results/"],
  },
  { href: "/analytics/", label: "nav.analytics", icon: ChartLine },
  { href: "/settings/", label: "nav.settings", icon: Settings },
];

function Navigation({ onNavigate }: { onNavigate?: () => void }) {
  const t = useT();
  const pathname = `${usePathname().replace(/\/$/, "")}/`;
  return (
    <nav aria-label={t("nav.main")}>
      <ul className="space-y-1">
        {NAV.map(({ href, label, icon: Icon, also = [] }) => {
          const current = [href, ...also].includes(pathname);
          return (
            <li key={href}>
              <Link
                href={href}
                onClick={onNavigate}
                aria-current={current ? "page" : undefined}
                className={cn(
                  "flex min-h-11 items-center gap-3 rounded-control px-3 transition-colors duration-150 md:min-h-10",
                  current ? "bg-soft font-semibold text-primary" : "text-muted hover:bg-soft hover:text-ink",
                )}
              >
                <Icon className="size-5 shrink-0" aria-hidden />
                {t(label)}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

function Account() {
  const t = useT();
  const client = useQueryClient();
  const me = useMe();
  const update = useUpdateMe();
  return (
    <div className="border-t pt-4">
      <p className="truncate px-3 text-[13px] leading-5 text-muted" title={me.data?.email}>
        {me.data?.email}
      </p>
      <div className="px-1">
        <LanguageSwitch
          onChange={(locale) => {
            setLocale(locale);
            update.mutate({ locale });
          }}
        />
      </div>
      <Button
        variant="ghost"
        className="w-full justify-start px-3 font-normal"
        onClick={async () => {
          await (await authClient()).signOut();
          client.clear();
        }}
      >
        <LogOut aria-hidden />
        {t("nav.signOut")}
      </Button>
    </div>
  );
}

/** Navigation and the sign-in guard around every private page. */
export function AppShell({ children }: { children: ReactNode }) {
  const t = useT();
  const router = useRouter();
  const pathname = usePathname();
  const status = useSessionStatus();
  const me = useMe(status === "in");
  const [drawer, setDrawer] = useState(false);

  useEffect(() => {
    if (status !== "out") return;
    const here = pathname + window.location.search;
    router.replace(`/login/?next=${encodeURIComponent(here)}`);
  }, [status, pathname, router]);

  // The saved profile wins over whatever this browser used before signing in.
  const { locale, theme } = me.data ?? {};
  useEffect(() => {
    if (locale) setLocale(locale);
    if (theme) setTheme(theme);
  }, [locale, theme]);

  if (status !== "in") {
    return (
      <div aria-busy="true" className="mx-auto max-w-[720px] space-y-4 px-4 py-16">
        <span className="sr-only">{t("common.loading")}</span>
        <Skeleton className="h-9 w-1/2" />
        <Skeleton className="h-6" />
      </div>
    );
  }

  return (
    <div className="lg:grid lg:min-h-dvh lg:grid-cols-[240px_minmax(0,1fr)]">
      <a
        href="#main"
        className="sr-only z-50 rounded-control bg-surface px-4 py-2 focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
      >
        {t("app.skip")}
      </a>
      <aside className="hidden border-r bg-surface lg:block">
        <div className="sticky top-0 flex h-[calc(100dvh-36px)] flex-col justify-between px-3 py-6">
          <div>
            <Link href="/" className="mb-7 flex items-center gap-2.5 px-3 text-base font-semibold">
              <BrandMark />
              {t("app.name")}
            </Link>
            <Navigation />
          </div>
          <Account />
        </div>
      </aside>
      <header className="sticky top-0 z-30 flex items-center justify-between border-b bg-surface px-4 py-2 md:px-6 lg:hidden">
        <span className="flex items-center gap-2.5 font-semibold">
          <BrandMark />
          {t("app.name")}
        </span>
        <Button
          variant="ghost"
          size="icon"
          aria-label={t("nav.open")}
          onClick={() => setDrawer(true)}
        >
          <Menu aria-hidden />
        </Button>
        <Dialog open={drawer} onOpenChange={setDrawer} title={t("app.name")} placement="drawer">
          <Navigation onNavigate={() => setDrawer(false)} />
          <div className="mt-6">
            <Account />
          </div>
        </Dialog>
      </header>
      <main
        id="main"
        tabIndex={-1}
        className="w-full max-w-[1184px] px-4 py-6 outline-none md:px-6 lg:px-10 lg:py-9"
      >
        {children}
      </main>
    </div>
  );
}
