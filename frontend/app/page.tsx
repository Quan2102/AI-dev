"use client";

import { FileUp, ListChecks, MessageSquareQuote, Target } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { BrandMark } from "@/components/brand-mark";
import { AnswerBubble, QuestionBubble } from "@/components/chat/message-view";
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
    <div className="mx-auto max-w-[1280px] px-4 md:px-6 lg:px-8">
      <header className="flex items-center justify-between py-4">
        <span className="flex items-center gap-2.5 text-base font-semibold">
          <BrandMark />
          {t("app.name")}
        </span>
        <div className="rounded-control border bg-surface">
          <LanguageSwitch />
        </div>
      </header>

      <main id="main">
        <div className="grid items-center gap-x-12 gap-y-12 pt-10 md:pt-14 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:pt-16">
          <section>
            <h1 className="text-[32px] leading-[42px] font-bold md:text-[44px] md:leading-[56px]">
              {t("landing.title")}
            </h1>
            <p className="mt-5 max-w-[560px] text-base leading-7 text-muted md:text-[17px]">
              {t("landing.lead")}
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Button asChild className="px-6">
                <Link href="/register">{t("landing.start")}</Link>
              </Button>
              <Button asChild variant="outline" className="px-6">
                <Link href="/login">{t("landing.login")}</Link>
              </Button>
            </div>
          </section>

          <section className="panel overflow-hidden shadow-lift">
            <p className="border-b px-5 py-3 text-[13px] leading-5 text-muted">
              {t("landing.example")}
            </p>
            <div className="p-4 md:p-6">
              <QuestionBubble>{t("landing.q")}</QuestionBubble>
              <AnswerBubble>
                <CitedText
                  text={t("landing.a")}
                  numbers={[1, 2]}
                  active={active}
                  onSelect={setActive}
                  className="text-base leading-7"
                />
              </AnswerBubble>
              <ol aria-label={t("source.heading")} className="mt-6 grid gap-3 sm:grid-cols-2">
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
        </div>

        <section className="mt-20 md:mt-24">
          <h2 className="md:text-[24px] md:leading-8">{t("landing.stepsTitle")}</h2>
          <ol className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map(({ step, icon: Icon, tint }) => (
              <li key={step} className="panel p-5">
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
