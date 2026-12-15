"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { AccountForm } from "@/components/auth/account-form";
import { AuthLayout } from "@/components/auth/auth-layout";
import { authClient } from "@/lib/auth/client";
import { safeNext } from "@/lib/auth/session";
import { IS_DEMO } from "@/lib/env";
import { useT } from "@/lib/i18n";

function Login() {
  const t = useT();
  const router = useRouter();
  const next = useSearchParams().get("next");
  return (
    <AuthLayout
      title={t("auth.loginTitle")}
      footer={
        <div className="space-y-2">
          <p>
            {t("auth.noAccount")}{" "}
            <Link className="text-primary underline" href="/register/">
              {t("auth.register")}
            </Link>
          </p>
          <p>
            <Link className="text-primary underline" href="/reset/">
              {t("auth.forgot")}
            </Link>
          </p>
          {IS_DEMO && <p className="border-t pt-4 text-[13px] leading-5">{t("auth.demoAccount")}</p>}
        </div>
      }
    >
      <AccountForm
        action={t("auth.login")}
        email
        password="current"
        onSubmit={async ({ email, password }) => {
          await (await authClient()).signIn(email, password);
          router.replace(safeNext(next));
        }}
      />
    </AuthLayout>
  );
}

export default function LoginPage() {
  return (
    <Suspense>
      <Login />
    </Suspense>
  );
}
