"use client";

import Link from "next/link";
import { ArrowUp, SquarePen, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useWorkspace } from "@/features/workspace/provider";
import type { useSubmission } from "./submission";
import { cn } from "@/lib/utils";

export function Composer({ value, change, submission, large, resolves, clearResolution }: {
  value: string;
  change: (text: string) => void;
  submission: ReturnType<typeof useSubmission>;
  large?: boolean;
  resolves?: string;
  clearResolution?: () => void;
}) {
  const { active } = useWorkspace();
  const busy = Boolean(active) || submission.pending || Boolean(submission.uncertain);
  return <form aria-label="Research question" onSubmit={(event) => {
    event.preventDefault();
    if (!busy) void submission.submit(value, resolves);
  }}>
    {resolves && <div className="mb-2 flex items-center justify-between gap-3 rounded-lg border border-warning/25 bg-warning/8 px-3 py-1.5 text-xs text-warning">
      <span>Resolving clarification. Include the complete question.</span>
      <Button size="sm" variant="ghost" type="button" aria-label="Clear clarification selection" onClick={clearResolution}><X /></Button>
    </div>}
    <div className={cn(
      "relative overflow-hidden rounded-xl border border-border bg-surface transition-colors focus-within:border-primary/55",
      large ? "shadow-[0_12px_36px_#00000022]" : "",
    )}>
      <label htmlFor="question" className="sr-only">Research question</label>
      <textarea id="question" name="question" maxLength={2000} rows={large ? 3 : 2}
        aria-describedby="question-help" placeholder={resolves ? "Restate the full research question…" : large ? "Ask about a company, market move, or filing…" : "Ask a research question…"}
        value={value} onChange={(event) => change(event.currentTarget.value)}
        className={cn("block max-h-44 w-full resize-y bg-transparent px-4 pb-1 text-[14px] leading-relaxed text-foreground outline-none placeholder:text-muted-foreground focus-visible:outline-none", large ? "min-h-[96px] pt-4" : "min-h-[64px] pt-3")} />
      <div className="flex flex-wrap items-center justify-between gap-2 px-3 pb-3 pt-1">
        <span id="question-help" className="flex min-w-0 items-center gap-1.5 px-1 text-[11px] text-muted-foreground">
          <SquarePen className="size-3 shrink-0" aria-hidden="true" />Each question starts independent research.
        </span>
        <Button type="submit" size={large ? "default" : "sm"} disabled={busy || !value.trim()}
          aria-busy={submission.pending}>{submission.pending ? "Submitting…" : large ? "Start research" : "Submit question"}
          <ArrowUp aria-hidden="true" />
        </Button>
      </div>
    </div>
    {active && <p role="status" className="mt-2 text-xs text-warning">
      Research is active in <Link className="font-medium underline underline-offset-2" href={"/research/" + active.sessionId}>{active.title}</Link>.
    </p>}
    {submission.error && <div className="mt-2 space-y-2 rounded-lg border border-warning/25 bg-warning/5 p-3">
      <p role="alert" className="text-xs leading-relaxed text-warning">{submission.error}</p>
      <div className="flex flex-wrap items-center gap-2">
        {submission.uncertain && <Button type="button" variant="outline" size="sm" disabled={submission.pending}
          onClick={() => void submission.reconcile()}>Check conversation history</Button>}
        {submission.created && <Button asChild variant="ghost" size="sm"><Link href={"/research/" + submission.created}>Open created conversation</Link></Button>}
      </div>
    </div>}
  </form>;
}
