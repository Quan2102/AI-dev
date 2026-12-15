"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { AccountForm } from "@/components/auth/account-form";
import { AuthLayout } from "@/components/auth/auth-layout";
import { Notice } from "@/components/ui/notice";
import { authClient } from "@/lib/auth/client";
import { HOME } from "@/lib/auth/session";
import { useT } from "@/lib/i18n";

export default function RegisterPage() {
  const t = useT();
  const router = useRouter();
  const [confirmEmail, setConfirmEmail] = useState<string | null>(null);
  return (
    <AuthLayout
      title={t("auth.registerTitle")}
      footer={
        <p>
          {t("auth.haveAccount")}{" "}
          <Link className="text-primary underline" href="/login/">
            {t("auth.login")}
          </Link>
        </p>
      }
    >
      {confirmEmail ? (
        <Notice tone="info">{t("auth.confirmEmail", { email: confirmEmail })}</Notice>
      ) : (
        <AccountForm
          action={t("auth.register")}
          email
          password="new"
          onSubmit={async ({ email, password }) => {
            const result = await (await authClient()).signUp(email, password);
            if (result === "confirm_email") setConfirmEmail(email);
            else router.replace(HOME);
          }}
        />
      )}
    </AuthLayout>
  );
}
