"use client";

import { type FormEvent, useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Field, Input } from "@/components/ui/field";
import { Notice } from "@/components/ui/notice";
import { errorText } from "@/lib/errors";
import { useT } from "@/lib/i18n";
import { useSaveWorkspace } from "@/lib/queries";
import type { Workspace } from "@/lib/types";

type Props = {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  /** Given when renaming, absent when creating. */
  workspace?: Workspace;
  onSaved?: (workspace: Workspace) => void;
};

export function WorkspaceDialog({ open, onOpenChange, workspace, onSaved }: Props) {
  const t = useT();
  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title={workspace ? t("workspace.rename") : t("workspace.create")}
      description={workspace ? undefined : t("workspace.createHint")}
    >
      <TitleForm
        workspace={workspace}
        onSaved={(saved) => {
          onOpenChange(false);
          onSaved?.(saved);
        }}
      />
    </Dialog>
  );
}

type FormProps = { workspace?: Workspace; onSaved: (workspace: Workspace) => void };

function TitleForm({ workspace, onSaved }: FormProps) {
  const t = useT();
  const save = useSaveWorkspace(workspace?.id);
  const [title, setTitle] = useState(workspace?.title ?? "");
  const [checked, setChecked] = useState(false);
  const missing = title.trim() === "";

  function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    if (!missing) save.mutate(title.trim(), { onSuccess: onSaved });
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      {save.isError && <Notice tone="error">{errorText(t, save.error)}</Notice>}
      <Field
        label={t("workspace.name")}
        error={checked && missing ? t("workspace.nameMissing") : null}
      >
        {(control) => (
          <Input
            {...control}
            value={title}
            maxLength={120}
            onChange={(event) => setTitle(event.target.value)}
          />
        )}
      </Field>
      <Button type="submit" pending={save.isPending} className="w-full">
        {workspace ? t("workspace.saveName") : t("workspace.create")}
      </Button>
    </form>
  );
}
