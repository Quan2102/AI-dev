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

type NavigationProps = { onNavigate?: () => void; vertical?: boolean };

function Navigation({ onNavigate, vertical }: NavigationProps) {
  const t = useT();
  const pathname = `${usePathname().replace(/\/$/, "")}/`;
  return (
    <nav aria-label={t("nav.main")}>
      <ul className={vertical ? "space-y-1" : "flex gap-1"}>
        {NAV.map(({ href, label, icon: Icon, also = [] }) => {
          const current = [href, ...also].includes(pathname);
          return (
            <li key={href}>
              <Link
                href={href}
                onClick={onNavigate}
                aria-current={current ? "page" : undefined}
                className={cn(
                  "flex min-h-11 items-center gap-2 rounded-control border px-3 whitespace-nowrap transition-colors duration-150 md:min-h-10",
                  current
                    ? "border-primary/40 bg-soft font-semibold text-ink [&_svg]:text-primary"
                    : "border-transparent text-muted hover:bg-soft hover:text-ink",
                )}
              >
                <Icon className="size-4.5 shrink-0" aria-hidden />
                {t(label)}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

function Account({ vertical }: { vertical?: boolean }) {
  const t = useT();
  const client = useQueryClient();
  const me = useMe();
  const update = useUpdateMe();
  return (
    <div className={vertical ? "space-y-3 border-t pt-4" : "flex items-center gap-3"}>
      <div className={cn("rounded-control border", vertical && "w-fit")}>
        <LanguageSwitch
          onChange={(locale) => {
            setLocale(locale);
            update.mutate({ locale });
          }}
        />
      </div>
      <div className="flex items-center gap-2">
        <span
          aria-hidden
          className="bg-brand-text grid size-9 shrink-0 place-items-center rounded-full font-semibold text-white uppercase"
        >
          {me.data?.email[0]}
        </span>
        <p
          className={cn(
            "min-w-0 truncate text-[13px] leading-5 text-muted",
            !vertical && "hidden max-w-[150px] xl:block",
          )}
          title={me.data?.email}
        >
          {me.data?.email}
        </p>
      </div>
      <Button
        variant="ghost"
        className="px-2.5 font-normal"
        onClick={async () => {
          await (await authClient()).signOut();
          client.clear();
        }}
      >
        <LogOut aria-hidden />
        <span className={cn(!vertical && "sr-only xl:not-sr-only")}>{t("nav.signOut")}</span>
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
    // "system" is also the value of a profile in which nobody chose a theme.
    if (theme && theme !== "system") setTheme(theme);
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
    <>
      <a
        href="#main"
        className="sr-only z-50 rounded-control bg-surface px-4 py-2 focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
      >
        {t("app.skip")}
      </a>
      <header className="sticky top-0 z-30 border-b bg-canvas/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-[1344px] items-center justify-between gap-4 px-4 md:px-6 lg:px-8">
          <Link href="/" className="flex items-center gap-2.5 text-base font-semibold whitespace-nowrap">
            <BrandMark />
            {t("app.name")}
          </Link>
          <div className="hidden lg:block">
            <Navigation />
          </div>
          <div className="hidden lg:block">
            <Account />
          </div>
          <Button
            variant="ghost"
            size="icon"
            className="lg:hidden"
            aria-label={t("nav.open")}
            onClick={() => setDrawer(true)}
          >
            <Menu aria-hidden />
          </Button>
        </div>
        <Dialog open={drawer} onOpenChange={setDrawer} title={t("app.name")} placement="drawer">
          <Navigation vertical onNavigate={() => setDrawer(false)} />
          <div className="mt-6">
            <Account vertical />
          </div>
        </Dialog>
      </header>
      <main
        id="main"
        tabIndex={-1}
        className="mx-auto w-full max-w-[1344px] px-4 py-6 outline-none md:px-6 lg:px-8 lg:py-8"
      >
        {children}
      </main>
    </>
  );
}
