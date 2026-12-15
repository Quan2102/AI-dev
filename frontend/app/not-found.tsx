"use client";

import Link from "next/link";
import { PageTitle } from "@/components/shell/page-title";
import { Button } from "@/components/ui/button";
import { useT } from "@/lib/i18n";

export default function NotFound() {
  const t = useT();
  return (
    <main id="main" className="mx-auto max-w-[720px] px-4 py-24">
      <PageTitle>{t("notFound.title")}</PageTitle>
      <p className="mt-2 text-muted">{t("notFound.text")}</p>
      <Button asChild className="mt-6">
        <Link href="/">{t("notFound.home")}</Link>
      </Button>
    </main>
  );
}
