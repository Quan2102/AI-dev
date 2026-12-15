"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { BrandMark } from "@/components/brand-mark";
import { LanguageSwitch } from "@/components/language-switch";
import { PageTitle } from "@/components/shell/page-title";
import { useT } from "@/lib/i18n";

type Props = { title: string; children: ReactNode; footer?: ReactNode };

export function AuthLayout({ title, children, footer }: Props) {
  const t = useT();
  return (
    <div className="mx-auto max-w-[1120px] px-4 md:px-6 lg:px-8">
      <header className="flex items-center justify-between py-4">
        <Link href="/" className="flex items-center gap-2.5 text-base font-semibold">
          <BrandMark />
          {t("app.name")}
        </Link>
        <LanguageSwitch />
      </header>
      <main id="main" className="mx-auto max-w-[448px] pt-8 pb-16 md:pt-14">
        <div className="rounded-panel border bg-surface p-5 md:p-8">
          <PageTitle>{title}</PageTitle>
          <div className="mt-6">{children}</div>
        </div>
        {footer && <div className="mt-6 text-muted">{footer}</div>}
      </main>
    </div>
  );
}
