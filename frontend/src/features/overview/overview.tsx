"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, BadgeCheck, CircleAlert, Layers3 } from "lucide-react";
import { useWorkspace } from "@/features/workspace/provider";
import { Composer } from "@/features/research/composer";
import { useSubmission } from "@/features/research/submission";
import { ApiFailure, Loading } from "@/components/layout/states";
import { api } from "@/lib/api/client";
import type { Overview, SessionFilter } from "@/lib/api/types";
import { count } from "@/lib/formatting";
import { cn } from "@/lib/utils";

export function OverviewPage() {
  const router = useRouter();
  const [question, setQuestion] = useState("");
  const { filter, setFilter } = useWorkspace();
  const stats = useQuery({ queryKey: ["overview"], queryFn: ({ signal }) => api.overview(signal) });
  const submission = useSubmission(undefined, (run) => {
    setQuestion("");
    setFilter("all");
    router.push("/research/" + run.session_id);
  });

  return <div className="mx-auto w-full max-w-[910px] px-5 pt-[clamp(50px,14vh,146px)] pb-14 sm:px-9">
    <h1 className="mb-5 text-[clamp(26px,3.2vw,39px)] font-semibold leading-tight tracking-[-0.065em]">
      What are you researching?
    </h1>
    <Composer large value={question} change={setQuestion} submission={submission} />
    <div className="mt-7">
      {stats.isPending && <Loading>Loading session statistics…</Loading>}
      {stats.isError && <ApiFailure error={stats.error} retry={stats.refetch} />}
      {stats.data && <OverviewCards stats={stats.data} filter={filter} select={setFilter} />}
    </div>
  </div>;
}

export function OverviewCards({ stats, filter, select }: { stats: Overview; filter: SessionFilter; select: (value: SessionFilter) => void }) {
  const review = stats.needs_review;
  const cards = [
    { value: "all", title: "Total sessions", number: stats.total_sessions, Icon: Layers3, shift: "text-accent-text",
      description: "All research conversations" },
    { value: "sufficient", title: "Sufficient sessions", number: stats.sufficient_sessions, Icon: BadgeCheck, shift: "text-success",
      description: "Latest completed result is sufficient" },
    { value: "needs_review", title: "Needs review", number: review.total, Icon: CircleAlert, shift: "text-warning",
      description: count(review.unread_results) + " unread · " + count(review.awaiting_input) + " awaiting input",
      explanation: "Unique conversations with an unread completed result or unresolved clarification. " +
        count(review.overlap) + " in both groups.", },
  ] as const;

  return <section aria-label="Session statistics" className="grid gap-3 sm:grid-cols-3">
    {cards.map((card) => <button key={card.value} type="button" aria-pressed={filter === card.value}
      aria-describedby={"filter-" + card.value} onClick={() => select(card.value)} title={"Filter sidebar · " + card.title}
      className={cn("group min-w-0 cursor-pointer rounded-xl border bg-surface p-4 text-left transition-colors hover:border-primary/45 hover:bg-surface-raised",
        filter === card.value ? "border-primary/45 bg-primary/[0.055]" : "border-border")}>
      <span className="flex items-center justify-between gap-2">
        <card.Icon className={cn("size-[17px]", card.shift)} aria-hidden="true" />
        <ArrowUpRight className="size-3.5 text-muted-foreground group-hover:text-accent-text" aria-hidden="true" />
      </span>
      <span className="mt-4 block text-[28px] font-semibold leading-none tracking-[-0.06em] tabular-nums">{count(card.number)}</span>
      <span className="mt-2 block text-[13px] font-medium">{card.title}</span>
      <span id={"filter-" + card.value} className="mt-1 block text-[10px] leading-snug text-muted-foreground">
        {card.description}{card.value === "needs_review" && <span className="sr-only">. {card.explanation}</span>}
      </span>
    </button>)}
  </section>;
}
