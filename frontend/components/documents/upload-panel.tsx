"use client";

import { FileUp } from "lucide-react";
import { type DragEvent, useId, useState } from "react";
import { ConsentGate } from "@/components/consent-gate";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { errorText } from "@/lib/errors";
import { useT } from "@/lib/i18n";
import { useLocale } from "@/lib/preferences";
import { useUpload } from "@/lib/queries";
import { ACCEPTED } from "@/lib/upload";
import { cn } from "@/lib/utils";

const SAMPLES = { vi: "mat-ma-hoc-co-ban.txt", en: "cryptography-basics.txt" };

type Props = { workspaceId: string; offerSample: boolean };

export function UploadPanel(props: Props) {
  return (
    <ConsentGate>
      <UploadForm {...props} />
    </ConsentGate>
  );
}

function UploadForm({ workspaceId, offerSample }: Props) {
  const t = useT();
  const locale = useLocale();
  const id = useId();
  const upload = useUpload(workspaceId);
  const [name, setName] = useState("");
  const [percent, setPercent] = useState(0);
  const [dragging, setDragging] = useState(false);

  function send(file: File | undefined) {
    if (!file || upload.isPending) return;
    setName(file.name);
    setPercent(0);
    upload.mutate({ file, onProgress: setPercent });
  }

  async function sendSample() {
    const sample = SAMPLES[locale];
    const response = await fetch(`/samples/${sample}`);
    send(new File([await response.blob()], sample, { type: "text/plain" }));
  }

  function drop(event: DragEvent) {
    event.preventDefault();
    setDragging(false);
    send(event.dataTransfer.files[0]);
  }

  return (
    <div>
      <div
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={drop}
        className={cn(
          "rounded-panel border-2 border-dashed border-control bg-surface px-4 py-10 transition-colors text-center has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-primary",
          dragging && "border-primary bg-soft",
        )}
      >
        <span
          aria-hidden
          className="mx-auto grid size-12 place-items-center rounded-panel bg-soft text-primary"
        >
          <FileUp className="size-6" />
        </span>
        {upload.isPending ? (
          <div className="mx-auto mt-3 max-w-[360px]">
            <label htmlFor={`${id}-progress`} className="break-words">
              {t("document.uploading", { name })}
            </label>
            <progress
              id={`${id}-progress`}
              max={100}
              value={percent}
              className="mt-2 block h-2 w-full accent-primary"
            />
          </div>
        ) : (
          <>
            <p className="mt-3">
              <label
                htmlFor={id}
                className="font-semibold text-primary underline underline-offset-2"
              >
                {t("document.choose")}
              </label>{" "}
              {t("document.orDrop")}
            </p>
            <input
              id={id}
              type="file"
              accept={ACCEPTED}
              className="sr-only"
              onChange={(event) => {
                send(event.target.files?.[0]);
                event.target.value = "";
              }}
            />
            <p className="mt-1 text-[13px] leading-5 text-muted">{t("document.limits")}</p>
            {offerSample && (
              <Button variant="outline" size="small" className="mt-4" onClick={sendSample}>
                {t("document.sample")}
              </Button>
            )}
          </>
        )}
      </div>
      {upload.isError && (
        <Notice tone="error" className="mt-3">
          <span className="font-medium">{name}:</span> {errorText(t, upload.error)}
        </Notice>
      )}
    </div>
  );
}
