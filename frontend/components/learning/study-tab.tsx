"use client";

import Link from "next/link";
import { MasteryScales } from "@/components/charts/mastery-scales";
import { Button } from "@/components/ui/button";
import { EmptyState, QueryView } from "@/components/ui/states";
import { useT } from "@/lib/i18n";
import { useDocuments, useMastery, useRecommendations } from "@/lib/queries";
import { NextStep } from "./next-step";

const SHOWN = 3;

/** What to do next in one workspace: ranked activities, summaries and current scores. */
export function StudyTab({ workspaceId }: { workspaceId: string }) {
  const t = useT();
  const documents = useDocuments(workspaceId);
  const recommendations = useRecommendations(workspaceId);
  const mastery = useMastery(workspaceId);
  const ready = documents.data?.filter(({ status }) => status === "ready") ?? [];
  return (
    <QueryView query={recommendations}>
      {(items) =>
        items.length === 0 ? (
          <div className="max-w-[720px]">
            <EmptyState
              action={
                <Button asChild>
                  <Link href={`/workspace/?id=${workspaceId}&tab=documents`}>
                    {t("chat.upload")}
                  </Link>
                </Button>
              }
            >
              {t("analytics.noTopics")}
            </EmptyState>
          </div>
        ) : (
          <div className="grid items-start gap-x-6 gap-y-10 lg:grid-cols-[minmax(0,1fr)_360px]">
            <section aria-labelledby="activities">
              <h2 id="activities" className="mb-3">
                {t("study.activities")}
              </h2>
              <ol className="space-y-4">
                {items.slice(0, SHOWN).map((recommendation) => (
                  <li key={recommendation.topic.id}>
                    <NextStep workspaceId={workspaceId} recommendation={recommendation} />
                  </li>
                ))}
              </ol>
            </section>
            {ready.length > 0 && (
              <section aria-labelledby="summaries">
                <h2 id="summaries" className="mb-3">
                  {t("study.summaries")}
                </h2>
                <ul className="divide-y panel px-4 md:px-5">
                  {ready.map(({ id, filename }) => (
                    <li key={id} className="py-3">
                      <Link
                        href={`/summary/?document=${id}`}
                        className="break-words text-primary underline"
                      >
                        {filename}
                      </Link>
                    </li>
                  ))}
                </ul>
              </section>
            )}
            <section aria-labelledby="mastery" className="lg:col-span-2">
              <h2 id="mastery" className="mb-3">
                {t("mastery.title")}
              </h2>
              <QueryView query={mastery}>{(topics) => <MasteryScales topics={topics} />}</QueryView>
            </section>
          </div>
        )
      }
    </QueryView>
  );
}
