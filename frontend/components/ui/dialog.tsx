"use client";

import { X } from "lucide-react";
import { AlertDialog, Dialog as Primitive } from "radix-ui";
import { type ReactNode, useState } from "react";
import { errorText } from "@/lib/errors";
import { useT } from "@/lib/i18n";
import { Button } from "./button";
import { Notice } from "./notice";

const overlay = "fixed inset-0 z-40 bg-slate-900/50";
const panel =
  "fixed top-1/2 left-1/2 z-50 max-h-[calc(100dvh-32px)] w-[calc(100vw-32px)] max-w-[440px] -translate-1/2 overflow-y-auto rounded-panel border bg-surface p-6 shadow-lg";

/** "sheet" rises from the bottom edge; "drawer" opens at the left edge. */
const placements = {
  center: panel,
  sheet:
    "fixed inset-x-0 bottom-0 z-50 max-h-[80dvh] overflow-y-auto rounded-t-panel border-t bg-surface p-4 pb-8 shadow-lg",
  drawer: "fixed inset-y-0 left-0 z-50 w-[280px] overflow-y-auto border-r bg-surface p-4 shadow-lg",
};

type DialogProps = {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description?: string;
  children: ReactNode;
  placement?: keyof typeof placements;
};

export function Dialog({
  open,
  onOpenChange,
  title,
  description,
  children,
  placement = "center",
}: DialogProps) {
  const t = useT();
  return (
    <Primitive.Root open={open} onOpenChange={onOpenChange}>
      <Primitive.Portal>
        <Primitive.Overlay className={overlay} />
        <Primitive.Content
          className={placements[placement]}
          onOpenAutoFocus={(event) => {
            // In a form, start in the first field instead of on the close button.
            const field = (event.currentTarget as HTMLElement).querySelector<HTMLElement>(
              "input, select, textarea",
            );
            if (!field) return;
            event.preventDefault();
            field.focus();
          }}
          {...(!description && { "aria-describedby": undefined })}
        >
          <div className="flex items-start justify-between gap-4">
            <Primitive.Title className="text-lg leading-7 font-semibold">{title}</Primitive.Title>
            <Primitive.Close asChild>
              <Button
                variant="ghost"
                size="icon"
                aria-label={t("common.close")}
                className="-mt-2 -mr-2"
              >
                <X aria-hidden />
              </Button>
            </Primitive.Close>
          </div>
          {description && (
            <Primitive.Description className="mt-1 text-muted">{description}</Primitive.Description>
          )}
          <div className="mt-4">{children}</div>
        </Primitive.Content>
      </Primitive.Portal>
    </Primitive.Root>
  );
}

type ConfirmProps = {
  trigger: ReactNode;
  title: string;
  description: string;
  action: string;
  tone?: "danger" | "primary";
  onConfirm: () => Promise<unknown>;
};

/** Confirmation for an action that cannot be undone. It stays open when the action fails. */
export function ConfirmDialog({ trigger, title, description, action, tone = "danger", onConfirm }: ConfirmProps) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const [failure, setFailure] = useState<unknown>(null);

  async function confirm() {
    setPending(true);
    setFailure(null);
    try {
      await onConfirm();
      setOpen(false);
    } catch (error) {
      setFailure(error);
    } finally {
      setPending(false);
    }
  }

  return (
    <AlertDialog.Root open={open} onOpenChange={setOpen}>
      <AlertDialog.Trigger asChild>{trigger}</AlertDialog.Trigger>
      <AlertDialog.Portal>
        <AlertDialog.Overlay className={overlay} />
        <AlertDialog.Content className={panel}>
          <AlertDialog.Title className="text-lg leading-7 font-semibold break-words">
            {title}
          </AlertDialog.Title>
          <AlertDialog.Description className="mt-2 text-muted">{description}</AlertDialog.Description>
          {failure !== null && (
            <Notice tone="error" className="mt-4">
              {errorText(t, failure)}
            </Notice>
          )}
          <div className="mt-6 flex flex-wrap justify-end gap-3">
            <AlertDialog.Cancel asChild>
              <Button variant="outline">{t("common.cancel")}</Button>
            </AlertDialog.Cancel>
            <Button variant={tone} pending={pending} onClick={confirm}>
              {action}
            </Button>
          </div>
        </AlertDialog.Content>
      </AlertDialog.Portal>
    </AlertDialog.Root>
  );
}
