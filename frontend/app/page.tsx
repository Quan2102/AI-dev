"use client";

import Link from "next/link";
import { useState } from "react";
import { LanguageSwitch } from "@/components/language-switch";
import { CitedText } from "@/components/sources/cited-text";
import { MarginNote } from "@/components/sources/margin-note";
import { Button } from "@/components/ui/button";
import { useT } from "@/lib/i18n";

const STEPS = [1, 2, 3, 4] as const;

export default function LandingPage() {
  const t = useT();
  const [active, setActive] = useState(1);
  return (
    <div className="mx-auto max-w-[1120px] px-4 md:px-6 lg:px-8">
      <header className="flex items-center justify-between py-4">
        <span className="text-base font-semibold">{t("app.name")}</span>
        <LanguageSwitch />
      </header>

      <main id="main">
        <section className="max-w-[720px] pt-12 md:pt-20">
          <h1 className="md:text-[40px] md:leading-[52px]">{t("landing.title")}</h1>
          <p className="mt-4 text-base leading-7 text-muted">{t("landing.lead")}</p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Button asChild>
              <Link href="/register">{t("landing.start")}</Link>
            </Button>
            <Button asChild variant="outline">
              <Link href="/login">{t("landing.login")}</Link>
            </Button>
          </div>
        </section>

        <section className="mt-16 rounded-panel border bg-surface p-4 md:p-8">
          <p className="text-[13px] leading-5 text-muted">{t("landing.example")}</p>
          <div className="mt-6 grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px] lg:gap-10">
            <div>
              <h2>{t("landing.q")}</h2>
              <CitedText
                text={t("landing.a")}
                numbers={[1, 2]}
                active={active}
                onSelect={setActive}
                className="mt-3 text-base leading-7"
              />
            </div>
            <ol aria-label={t("source.heading")} className="space-y-6">
              {([1, 2] as const).map((number) => (
                <MarginNote
                  key={number}
                  number={number}
                  title={t("landing.doc")}
                  location={{ page_start: number + 3, page_end: null, section: null }}
                  quote={t(`landing.quote${number}`)}
                  active={active === number}
                />
              ))}
            </ol>
          </div>
        </section>

        <section className="mt-16">
          <h2>{t("landing.stepsTitle")}</h2>
          <ol className="mt-4 grid gap-x-8 border-t md:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((step) => (
              <li key={step} className="border-b py-5 lg:border-b-0">
                <h3 className="font-semibold">
                  {step}. {t(`landing.step${step}`)}
                </h3>
                <p className="mt-1 text-muted">{t(`landing.step${step}Text`)}</p>
              </li>
            ))}
          </ol>
        </section>
      </main>

      <footer className="mt-16 border-t py-8 text-[13px] leading-5 text-muted">
        {t("landing.limits")}
      </footer>
    </div>
  );
}
