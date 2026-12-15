"use client";

import { useMutation } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { useId } from "react";
import { ConsentGate } from "@/components/consent-gate";
import { DeleteAccount } from "@/components/settings/delete-account";
import { AppShell } from "@/components/shell/app-shell";
import { PageTitle } from "@/components/shell/page-title";
import { Button } from "@/components/ui/button";
import { ChoiceGroup } from "@/components/ui/choice-group";
import { Notice } from "@/components/ui/notice";
import { QueryView } from "@/components/ui/states";
import { api } from "@/lib/api";
import { errorText } from "@/lib/errors";
import { useDate, useT } from "@/lib/i18n";
import { setLocale, setTheme, type Theme, useLocale, useTheme } from "@/lib/preferences";
import { useMe, useUpdateMe } from "@/lib/queries";
import type { Profile } from "@/lib/types";

const THEMES: Theme[] = ["system", "light", "dark"];

function Section({ title, children }: { title: string; children: ReactNode }) {
  const id = useId();
  return (
    <section aria-labelledby={id} className="border-t py-8">
      <h2 id={id} className="mb-4">
        {title}
      </h2>
      {children}
    </section>
  );
}

function download(data: unknown) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "studyflow-export.json";
  link.click();
  URL.revokeObjectURL(link.href);
}

function Settings({ profile }: { profile: Profile }) {
  const t = useT();
  const date = useDate();
  const locale = useLocale();
  const theme = useTheme();
  const update = useUpdateMe();
  const exportData = useMutation({
    mutationFn: () => api<unknown>("/me/export"),
    onSuccess: download,
  });
  const resetTime = new Date(profile.quota.resets_at).toLocaleString(locale, {
    hour: "2-digit",
    minute: "2-digit",
    day: "numeric",
    month: "numeric",
  });
  return (
    <div className="mx-auto max-w-[760px]">
      <PageTitle>{t("settings.title")}</PageTitle>
      <p className="mt-1 mb-8 break-words text-muted">{profile.email}</p>
      {update.isError && (
        <Notice tone="error" className="mb-6">
          {errorText(t, update.error)}
        </Notice>
      )}

      <Section title={t("settings.display")}>
        <div className="space-y-5">
          <ChoiceGroup
            legend={t("settings.language")}
            value={locale}
            choices={[
              { value: "vi", label: "Tiếng Việt" },
              { value: "en", label: "English" },
            ]}
            onChange={(value) => {
              setLocale(value);
              update.mutate({ locale: value });
            }}
          />
          <p className="text-[13px] leading-5 text-muted">{t("settings.languageHint")}</p>
          <ChoiceGroup
            legend={t("settings.theme")}
            value={theme}
            choices={THEMES.map((value) => ({ value, label: t(`settings.theme.${value}`) }))}
            onChange={(value) => {
              setTheme(value);
              update.mutate({ theme: value });
            }}
          />
        </div>
      </Section>

      <Section title={t("settings.quota")}>
        <p>
          {t("settings.quotaLeft", {
            remaining: profile.quota.remaining,
            limit: profile.quota.limit,
          })}{" "}
          {t("settings.quotaReset", { time: resetTime })}
        </p>
        <p className="mt-2 text-muted">{t("settings.quotaCost")}</p>
      </Section>

      <Section title={t("settings.privacy")}>
        <ConsentGate>
          <p>{t(profile.demo ? "consent.demo" : "consent.live")}</p>
          <p className="mt-2 text-muted">{t("consent.keep")}</p>
          <p className="mt-4">
            {profile.consent_at &&
              t("settings.consentGiven", { date: date(profile.consent_at) })}{" "}
            {t("settings.consentEffect")}
          </p>
          <Button
            variant="outline"
            className="mt-4"
            pending={update.isPending && update.variables.consent === false}
            onClick={() => update.mutate({ consent: false })}
          >
            {t("settings.withdraw")}
          </Button>
        </ConsentGate>
      </Section>

      <Section title={t("settings.data")}>
        <p>{t("settings.exportText")}</p>
        {exportData.isError && (
          <Notice tone="error" className="mt-4">
            {errorText(t, exportData.error)}
          </Notice>
        )}
        <Button
          variant="outline"
          className="mt-4"
          pending={exportData.isPending}
          onClick={() => exportData.mutate()}
        >
          {t("settings.export")}
        </Button>
        <p className="mt-8">{t("settings.deleteText")}</p>
        <div className="mt-4">
          <DeleteAccount email={profile.email} />
        </div>
      </Section>
    </div>
  );
}

function SettingsScreen() {
  const me = useMe();
  return <QueryView query={me}>{(profile) => <Settings profile={profile} />}</QueryView>;
}

export default function SettingsPage() {
  return (
    <AppShell>
      <SettingsScreen />
    </AppShell>
  );
}
