"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Field, Input } from "@/components/ui/field";
import { Notice } from "@/components/ui/notice";
import { api } from "@/lib/api";
import { authClient } from "@/lib/auth/client";
import { errorText } from "@/lib/errors";
import { useT } from "@/lib/i18n";

/** Typing the address makes an accidental deletion very unlikely. */
export function DeleteAccount({ email }: { email: string }) {
  const t = useT();
  const client = useQueryClient();
  const [open, setOpen] = useState(false);
  const [typed, setTyped] = useState("");
  const matches = typed.trim().toLowerCase() === email.toLowerCase();
  const remove = useMutation({
    mutationFn: () => api<void>("/me", { method: "DELETE" }),
    onSuccess: async () => {
      await (await authClient()).signOut();
      client.clear();
    },
  });
  return (
    <>
      <Button variant="danger" onClick={() => setOpen(true)}>
        {t("settings.delete")}
      </Button>
      <Dialog
        open={open}
        onOpenChange={(next) => {
          setOpen(next);
          setTyped("");
          remove.reset();
        }}
        title={t("settings.deleteTitle")}
        description={t("settings.deleteText")}
      >
        <form
          className="space-y-4"
          onSubmit={(event) => {
            event.preventDefault();
            if (matches) remove.mutate();
          }}
        >
          <Field label={t("settings.deleteConfirm", { email })}>
            {(control) => (
              <Input
                {...control}
                autoComplete="off"
                value={typed}
                onChange={(event) => setTyped(event.target.value)}
              />
            )}
          </Field>
          {remove.isError && <Notice tone="error">{errorText(t, remove.error)}</Notice>}
          <div className="flex flex-wrap justify-end gap-3">
            <Button variant="outline" onClick={() => setOpen(false)}>
              {t("common.cancel")}
            </Button>
            <Button type="submit" variant="danger" disabled={!matches} pending={remove.isPending}>
              {t("settings.deleteForever")}
            </Button>
          </div>
        </form>
      </Dialog>
    </>
  );
}
