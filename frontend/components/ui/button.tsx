import { cva, type VariantProps } from "class-variance-authority";
import { LoaderCircle } from "lucide-react";
import { Slot } from "radix-ui";
import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

const styles = cva(
  "inline-flex items-center justify-center gap-2 rounded-control border font-semibold whitespace-nowrap transition-[color,background-color,border-color,box-shadow,filter] duration-150 disabled:opacity-60 aria-disabled:opacity-60 [&_svg]:size-4 [&_svg]:shrink-0",
  {
    variants: {
      variant: {
        primary:
          "border-transparent bg-brand-text bg-origin-border text-on-primary not-disabled:hover:shadow-lift not-disabled:hover:brightness-110",
        outline: "border-control bg-raised text-ink not-disabled:hover:border-primary not-disabled:hover:bg-soft",
        ghost: "border-transparent text-ink enabled:hover:bg-soft",
        danger: "border-bad bg-transparent text-bad enabled:hover:bg-soft",
      },
      size: {
        default: "min-h-11 px-4 py-2 md:min-h-10",
        small: "min-h-9 px-3 py-1 text-[13px]",
        icon: "size-11 md:size-10",
      },
    },
    defaultVariants: { variant: "primary", size: "default" },
  },
);

type Props = ComponentProps<"button"> &
  VariantProps<typeof styles> & { asChild?: boolean; pending?: boolean };

export function Button({
  className,
  variant,
  size,
  asChild,
  pending = false,
  disabled,
  children,
  type = "button",
  ...props
}: Props) {
  const classes = cn(styles({ variant, size }), className);
  if (asChild) {
    return (
      <Slot.Root className={classes} {...props}>
        {children}
      </Slot.Root>
    );
  }
  return (
    <button
      className={classes}
      type={type}
      disabled={disabled || pending}
      aria-busy={pending || undefined}
      {...props}
    >
      {pending && <LoaderCircle className="animate-spin" aria-hidden />}
      {children}
    </button>
  );
}
