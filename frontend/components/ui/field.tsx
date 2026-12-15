import { type ComponentProps, type ReactNode, useId } from "react";
import { cn } from "@/lib/utils";

export const controlStyles =
  "w-full rounded-control border border-control bg-surface px-3 text-ink placeholder:text-muted aria-invalid:border-bad disabled:opacity-60";

type FieldProps = {
  label: string;
  hint?: ReactNode;
  error?: string | null;
  children: (control: {
    id: string;
    "aria-describedby"?: string;
    "aria-invalid"?: true;
  }) => ReactNode;
};

/** Label, control, hint and error, wired for assistive technology. */
export function Field({ label, hint, error, children }: FieldProps) {
  const id = useId();
  const message = error || hint;
  return (
    <div>
      <label htmlFor={id} className="mb-1 block font-medium">
        {label}
      </label>
      {children({
        id,
        "aria-describedby": message ? `${id}-message` : undefined,
        "aria-invalid": error ? true : undefined,
      })}
      {message && (
        <p
          id={`${id}-message`}
          className={cn("mt-1 text-[13px] leading-5", error ? "text-bad" : "text-muted")}
        >
          {message}
        </p>
      )}
    </div>
  );
}

export function Input({ className, ...props }: ComponentProps<"input">) {
  return <input className={cn(controlStyles, "h-11 md:h-10", className)} {...props} />;
}
