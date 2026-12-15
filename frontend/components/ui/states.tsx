"use client";

import type { UseQueryResult } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { errorText } from "@/lib/errors";
import { ApiError } from "@/lib/http";
import { useT } from "@/lib/i18n";
import { cn } from "@/lib/utils";
import { Button } from "./button";
import { Notice } from "./notice";

export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden className={cn("animate-pulse rounded-control bg-line", className)} />;
}

export function SkeletonRows({ rows = 3 }: { rows?: number }) {
  return (
    <div className="space-y-4 py-4">
      {Array.from({ length: rows }, (_, index) => (
        <Skeleton key={index} className="h-6" />
      ))}
    </div>
  );
}

export function EmptyState({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return (
    <div className="rounded-panel border border-dashed border-control bg-surface px-6 py-12 text-center">
      <p className="mx-auto max-w-[480px] text-muted">{children}</p>
      {action && <div className="mt-4 flex flex-wrap justify-center gap-3">{action}</div>}
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const t = useT();
  const requestId = error instanceof ApiError ? error.requestId : null;
  return (
    <Notice tone="error">
      <p>{errorText(t, error)}</p>
      {requestId && (
        <p className="text-[13px] leading-5 text-muted">
          {t("common.requestId", { id: requestId })}
        </p>
      )}
      {onRetry && (
        <Button variant="outline" size="small" className="mt-2" onClick={onRetry}>
          {t("common.retry")}
        </Button>
      )}
    </Notice>
  );
}

type QueryViewProps<T> = {
  query: UseQueryResult<T>;
  loading?: ReactNode;
  children: (data: T) => ReactNode;
};

/** One place for the loading, error and success states of a request. */
export function QueryView<T>({ query, loading, children }: QueryViewProps<T>) {
  const t = useT();
  if (query.data !== undefined) return children(query.data);
  if (query.isError) {
    const permanent = query.error instanceof ApiError && query.error.status === 404;
    return (
      <ErrorState error={query.error} onRetry={permanent ? undefined : () => void query.refetch()} />
    );
  }
  return (
    <div aria-busy="true">
      <span className="sr-only">{t("common.loading")}</span>
      {loading ?? <SkeletonRows />}
    </div>
  );
}
