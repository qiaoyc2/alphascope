import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { RunBadges } from "@/features/research/run-state";
import type { RunSummary } from "@/lib/api/types";

describe("terminal research outcome", () => {
  it("keeps execution completion, review, evidence and goal satisfaction separate", () => {
    const original = { status: "completed", evidence_quality: "partial", review_state: "read" } as RunSummary;
    const html = renderToStaticMarkup(<RunBadges run={original} goalSatisfied={false} />);
    expect(html).toContain("Completed");
    expect(html).toContain("Partial evidence");
    expect(html).toContain("Reviewed");
    expect(html).toContain("Research goal unresolved");
    expect(html).not.toContain("text-success");
  });
});
