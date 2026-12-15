"use client";

import { type FormEvent, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/field";
import { Notice } from "@/components/ui/notice";
import { errorText } from "@/lib/errors";
import { useT } from "@/lib/i18n";

export const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

type Props = {
  action: string;
  email?: boolean;
  /** "new" asks for a new password and checks its length. */
  password?: "current" | "new";
  passwordLabel?: string;
  onSubmit: (values: { email: string; password: string }) => Promise<void>;
};

export function AccountForm({ action, email, password, passwordLabel, onSubmit }: Props) {
  const t = useT();
  const form = useRef<HTMLFormElement>(null);
  const [values, setValues] = useState({ email: "", password: "" });
  const [checked, setChecked] = useState(false);
  const [pending, setPending] = useState(false);
  const [failure, setFailure] = useState<unknown>(null);

  const errors = {
    email: email && !EMAIL_PATTERN.test(values.email.trim()) ? t("auth.emailInvalid") : null,
    password:
      password === "new" && values.password.length < 8
        ? t("auth.passwordShort")
        : password && !values.password
          ? t("auth.passwordMissing")
          : null,
  };

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    setFailure(null);
    const invalid = errors.email ? "email" : errors.password ? "password" : null;
    if (invalid) {
      form.current?.querySelector<HTMLInputElement>(`[name=${invalid}]`)?.focus();
      return;
    }
    setPending(true);
    try {
      await onSubmit({ email: values.email.trim(), password: values.password });
    } catch (error) {
      setFailure(error);
    } finally {
      setPending(false);
    }
  }

  return (
    <form ref={form} onSubmit={submit} noValidate className="space-y-4">
      {failure !== null && <Notice tone="error">{errorText(t, failure)}</Notice>}
      {email && (
        <Field label={t("auth.email")} error={checked ? errors.email : null}>
          {(control) => (
            <Input
              {...control}
              name="email"
              type="email"
              autoComplete="email"
              value={values.email}
              onChange={(event) => setValues({ ...values, email: event.target.value })}
            />
          )}
        </Field>
      )}
      {password && (
        <Field
          label={passwordLabel ?? t("auth.password")}
          hint={password === "new" ? t("auth.passwordHint") : undefined}
          error={checked ? errors.password : null}
        >
          {(control) => (
            <Input
              {...control}
              name="password"
              type="password"
              maxLength={128}
              autoComplete={password === "new" ? "new-password" : "current-password"}
              value={values.password}
              onChange={(event) => setValues({ ...values, password: event.target.value })}
            />
          )}
        </Field>
      )}
      <Button type="submit" pending={pending} className="w-full">
        {action}
      </Button>
    </form>
  );
}
