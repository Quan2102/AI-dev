"use client";

import type { ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { QueryView } from "@/components/ui/states";
import { errorText } from "@/lib/errors";
import { useT } from "@/lib/i18n";
import { useMe, useUpdateMe } from "@/lib/queries";

/** Shows its children only after the learner has accepted the data notice. */
export function ConsentGate({ children }: { children: ReactNode }) {
  const t = useT();
  const me = useMe();
  const update = useUpdateMe();
  return (
    <QueryView query={me}>
      {(profile) =>
        profile.consent_at ? (
          children
        ) : (
          <section className="rounded-panel border bg-surface p-4 md:p-6" aria-labelledby="consent">
            <h2 id="consent">{t("consent.title")}</h2>
            <p className="mt-2">{t(profile.demo ? "consent.demo" : "consent.live")}</p>
            <p className="mt-2 text-muted">{t("consent.keep")}</p>
            {update.isError && (
              <Notice tone="error" className="mt-4">
                {errorText(t, update.error)}
              </Notice>
            )}
            <Button
              className="mt-4"
              pending={update.isPending}
              onClick={() => update.mutate({ consent: true })}
            >
              {t("consent.accept")}
            </Button>
          </section>
        )
      }
    </QueryView>
  );
}
