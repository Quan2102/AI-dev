"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { QuizSession } from "@/components/quiz/quiz-session";
import { ResultsView } from "@/components/quiz/results-view";
import { AppShell } from "@/components/shell/app-shell";
import { QueryView } from "@/components/ui/states";
import { useAttempt } from "@/lib/queries";

function Results() {
  const id = useSearchParams().get("attempt") ?? "";
  const attempt = useAttempt(id);
  return (
    <QueryView query={attempt}>
      {(data) =>
        data.state === "submitted" ? (
          <ResultsView attempt={data} />
        ) : (
          <QuizSession attemptId={id} />
        )
      }
    </QueryView>
  );
}

export default function ResultsPage() {
  return (
    <AppShell>
      <Suspense>
        <Results />
      </Suspense>
    </AppShell>
  );
}
