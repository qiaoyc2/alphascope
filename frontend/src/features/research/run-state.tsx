import { CircleAlert, CircleCheck, Clock3, OctagonX, Timer } from "lucide-react";
import type { RunSummary } from "@/lib/api/types";
import { evidenceLabel, executionLabel, isActive } from "@/lib/formatting";
import { cn } from "@/lib/utils";

export function RunBadges({ run, compact = false, goalSatisfied }: {
  run: RunSummary; compact?: boolean; goalSatisfied?: boolean;
}) {
  const status = run.status;
  const Icon = status === "completed" && goalSatisfied ? CircleCheck : status === "failed" ? OctagonX :
    status === "awaiting_input" || status === "cancellation_requested" ? CircleAlert : isActive(status) ? Timer : Clock3;
  const executionTone = status === "completed" && goalSatisfied ? "border-success/25 text-success" :
    status === "failed" ? "border-danger/25 text-danger" :
    status === "awaiting_input" || status === "cancellation_requested" ? "border-warning/25 text-warning" :
    isActive(status) ? "border-primary/30 text-accent-text" : "border-border text-muted-foreground";
  const evidenceTone = run.evidence_quality === "sufficient" ? "text-success" :
    run.evidence_quality === "partial" || run.evidence_quality === "conflicted" ? "text-warning" : "text-muted-foreground";
  const tag = "inline-flex items-center gap-1 rounded-md border bg-surface px-1.5 py-0.5 text-[10px] font-medium leading-relaxed";
  const closedClarification = status === "awaiting_input" && Boolean(run.clarification?.resolved_at);
  return <div className="flex flex-wrap items-center gap-1.5">
    <span title={closedClarification ? executionLabel(status) : undefined} className={cn(tag, closedClarification ? "border-border text-muted-foreground" : executionTone)}>
      <Icon className="size-3" aria-hidden="true" />{closedClarification ? "Clarification closed" : executionLabel(status)}</span>
    {(!compact || run.evidence_quality) && <span className={cn(tag, "border-border", evidenceTone)}>{evidenceLabel(run.evidence_quality)}</span>}
    {goalSatisfied != null && <span className={cn(tag, goalSatisfied ? "border-success/25 text-success" : "border-warning/25 text-warning")}>
      {goalSatisfied ? "Research goal met" : "Research goal unresolved"}
    </span>}
    {run.review_state && <span className={cn(tag, "border-border", run.review_state === "unread" ? "text-accent-text" : "text-muted-foreground")}>
      {run.review_state === "unread" ? "Unread result" : run.review_state === "read" ? "Reviewed" : "Unknown review state"}
    </span>}
  </div>;
}
