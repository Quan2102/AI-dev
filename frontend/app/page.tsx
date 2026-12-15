"use client";

import { FileUp, ListChecks, MessageSquareQuote, Target } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { BrandMark } from "@/components/brand-mark";
import { LanguageSwitch } from "@/components/language-switch";
import { CitedText } from "@/components/sources/cited-text";
import { MarginNote } from "@/components/sources/margin-note";
import { Button } from "@/components/ui/button";
import { useT } from "@/lib/i18n";
import { cn } from "@/lib/utils";

const STEPS = [
  { step: 1, icon: FileUp, tint: "bg-soft text-primary" },
  { step: 2, icon: MessageSquareQuote, tint: "bg-sky-tint text-sky-ink" },
  { step: 3, icon: ListChecks, tint: "bg-teal-tint text-teal-ink" },
  { step: 4, icon: Target, tint: "bg-plum-tint text-plum-ink" },
] as const;

export default function LandingPage() {
  const t = useT();
  const [active, setActive] = useState(1);
  return (
    // One tinted band runs behind the header and the first half of the example.
    <div className="relative isolate mx-auto max-w-[1120px] px-4 before:absolute before:top-0 before:left-1/2 before:-z-10 before:h-[560px] before:w-screen before:-translate-x-1/2 before:bg-band md:px-6 lg:px-8">
      <header className="flex items-center justify-between py-4">
        <span className="flex items-center gap-2.5 text-base font-semibold">
          <BrandMark />
          {t("app.name")}
        </span>
        <LanguageSwitch />
      </header>

      <main id="main">
        <section className="max-w-[800px] pt-12 md:pt-16">
          <h1 className="text-[30px] leading-[40px] font-bold md:text-[46px] md:leading-[58px]">
            {t("landing.title")}
          </h1>
          <p className="mt-5 max-w-[640px] text-base leading-7 text-muted md:text-[17px]">{t("landing.lead")}</p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Button asChild>
              <Link href="/register">{t("landing.start")}</Link>
            </Button>
            <Button asChild variant="outline">
              <Link href="/login">{t("landing.login")}</Link>
            </Button>
          </div>
        </section>

        <section className="mt-12 rounded-panel border bg-surface p-5 shadow-lift md:p-8">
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

        <section className="mt-20">
          <h2 className="md:text-[24px] md:leading-8">{t("landing.stepsTitle")}</h2>
          <ol className="mt-6 grid gap-x-8 gap-y-8 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map(({ step, icon: Icon, tint }) => (
              <li key={step}>
                <span
                  aria-hidden
                  className={cn("grid size-11 place-items-center rounded-control", tint)}
                >
                  <Icon className="size-5" />
                </span>
                <h3 className="mt-4 text-base font-semibold">
                  {step}. {t(`landing.step${step}`)}
                </h3>
                <p className="mt-1 text-muted">{t(`landing.step${step}Text`)}</p>
              </li>
            ))}
          </ol>
        </section>
      </main>

      <footer className="mt-20 border-t py-8 text-[13px] leading-5 text-muted">
        {t("landing.limits")}
      </footer>
    </div>
  );
}
