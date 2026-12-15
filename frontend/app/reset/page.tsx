"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { AccountForm } from "@/components/auth/account-form";
import { AuthLayout } from "@/components/auth/auth-layout";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { authClient } from "@/lib/auth/client";
import { useT } from "@/lib/i18n";

function Reset() {
  const t = useT();
  const token = useSearchParams().get("token");
  const [recovery, setRecovery] = useState(false);
  const [request, setRequest] = useState<{ path: string | null } | null>(null);
  const [done, setDone] = useState(false);

  // Supabase puts the recovery session in the URL fragment of its emailed link.
  useEffect(() => setRecovery(window.location.hash.includes("type=recovery")), []);

  const login = (
    <Link className="text-primary underline" href="/login/">
      {t("auth.login")}
    </Link>
  );

  if (done) {
    return (
      <AuthLayout title={t("auth.resetTitle")} footer={login}>
        <Notice tone="success">{t("auth.resetDone")}</Notice>
      </AuthLayout>
    );
  }
  if (token || recovery) {
    return (
      <AuthLayout title={t("auth.newPasswordTitle")} footer={login}>
        <AccountForm
          key="new-password"
          action={t("auth.savePassword")}
          password="new"
          passwordLabel={t("auth.newPassword")}
          onSubmit={async ({ password }) => {
            await (await authClient()).resetPassword(token, password);
            setDone(true);
          }}
        />
      </AuthLayout>
    );
  }
  return (
    <AuthLayout title={t("auth.resetTitle")} footer={login}>
      {request ? (
        <div className="space-y-4">
          <Notice tone="info">{t("auth.resetSent")}</Notice>
          {request.path && (
            <>
              <p className="text-muted">{t("auth.resetDemo")}</p>
              <Button asChild variant="outline">
                <Link href={request.path}>{t("auth.resetOpen")}</Link>
              </Button>
            </>
          )}
        </div>
      ) : (
        <AccountForm
          key="request"
          action={t("auth.resetSend")}
          email
          onSubmit={async ({ email }) =>
            setRequest(await (await authClient()).requestReset(email))
          }
        />
      )}
    </AuthLayout>
  );
}

export default function ResetPage() {
  return (
    <Suspense>
      <Reset />
    </Suspense>
  );
}
